"""Shared helpers for the lightweight CLI entrypoints."""

from __future__ import annotations

import json
import os
import time
from pathlib import Path
from typing import Any
from urllib import request

import requests

from ..core.rerank import ChunkRanker, PassageRanker
from ..core.types import Chunk, Passage, RankedChunk, RankedPassage
from ..runtime.core_pipeline import CorePipeline, CorePipelineConfig
from ..runtime.evaluation import (
    DeepSeekLinkLevelJudgeEvaluator,
    _DEFAULT_TWO_PASS_CRITIC_PROMPT,
    LinkLevelJudgeRunner,
    OpenAICompatibleLinkLevelJudgeEvaluator,
    OllamaLinkLevelJudgeEvaluator,
    OpenRouterLinkLevelJudgeEvaluator,
    TwoPassLinkLevelJudgeRunner,
)


# The real rerank service starts returning 500s on documents above roughly 1.6k chars.
# Keep a conservative cap so benchmark runs remain stable without switching to mock infra.
_RERANK_MAX_INPUT_CHARS = 1200
_DEFAULT_LOCAL_RERANK_BASE_URL = "http://127.0.0.1:8009"
_DEFAULT_OPENROUTER_RERANK_BASE_URL = "https://openrouter.ai/api/v1"


def load_jsonl(path: str | Path) -> list[dict[str, Any]]:
    items: list[dict[str, Any]] = []
    with Path(path).open("r", encoding="utf-8") as handle:
        for line in handle:
            line = line.strip()
            if line:
                items.append(json.loads(line))
    return items


def write_jsonl(path: str | Path, rows: list[dict[str, Any]]) -> None:
    output = Path(path)
    output.parent.mkdir(parents=True, exist_ok=True)
    with output.open("w", encoding="utf-8") as handle:
        for row in rows:
            handle.write(json.dumps(row, ensure_ascii=False))
            handle.write("\n")


def flatten_documents(sample: dict[str, Any]) -> list[Chunk]:
    chunks: list[Chunk] = []
    for index, document in enumerate(sample.get("documents", [])):
        doc_id = document["doc_id"]
        title = document.get("title", "")
        metadata = dict(document.get("metadata") or {})
        passages = document.get("passages") or []
        if passages:
            text = " ".join(passage.get("text", "") for passage in passages).strip()
        else:
            text = document.get("text", "")
        chunk_id = doc_id if len(sample.get("documents", [])) == 1 else f"{doc_id}:c{index}"
        chunks.append(Chunk(chunk_id=chunk_id, doc_id=doc_id, title=title, text=text, metadata=metadata))
    return chunks


class HttpRerankRanker:
    def __init__(self, base_url: str) -> None:
        self.base_url = base_url.rstrip("/")

    def _request(self, *, query: str, documents: list[str]) -> dict[str, Any]:
        payload = json.dumps({"query": query, "documents": [_trim_rerank_document(document) for document in documents]}).encode(
            "utf-8"
        )
        req = request.Request(
            f"{self.base_url}/rerank",
            data=payload,
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        with request.urlopen(req, timeout=30) as response:
            return json.loads(response.read().decode("utf-8"))

    def health_check(self) -> dict[str, Any]:
        return self._request(query="health check", documents=["ok", "fine"])

    def rank_chunks(self, *, query: str, chunks: list[Chunk], intent: str) -> list[RankedChunk]:
        documents = [f"{chunk.title}\n{chunk.text}".strip() for chunk in chunks]
        response = self._request(query=query, documents=documents)
        return _rank_response_to_chunk_results(chunks, response)

    def rank_passages(self, *, query: str, passages: list[Passage], intent: str) -> list[RankedPassage]:
        documents = [f"{passage.title}\n{passage.text}".strip() for passage in passages]
        response = self._request(query=query, documents=documents)
        return _rank_response_to_passage_results(passages, response)


class OpenRouterRerankRanker:
    def __init__(
        self,
        *,
        api_key: str,
        model: str = "cohere/rerank-v3.5",
        base_url: str = "https://openrouter.ai/api/v1",
        site_url: str | None = None,
        site_name: str | None = None,
        timeout_seconds: float = 120.0,
    ) -> None:
        self.api_key = api_key
        self.model = model
        self.base_url = base_url.rstrip("/")
        self.site_url = site_url
        self.site_name = site_name
        self.timeout_seconds = timeout_seconds

    def _headers(self) -> dict[str, str]:
        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json",
        }
        if self.site_url:
            headers["HTTP-Referer"] = self.site_url
        if self.site_name:
            headers["X-OpenRouter-Title"] = self.site_name
        return headers

    def _request(self, *, query: str, documents: list[str]) -> dict[str, Any]:
        trimmed_documents = [_trim_rerank_document(document) for document in documents]
        payload = {
            "model": self.model,
            "query": query,
            "documents": trimmed_documents,
            "top_n": len(trimmed_documents),
        }
        delays = [1.5, 4.0, 8.0]
        last_error: Exception | None = None
        for attempt, delay in enumerate(delays, start=1):
            try:
                response = requests.post(
                    f"{self.base_url}/rerank",
                    headers=self._headers(),
                    json=payload,
                    timeout=self.timeout_seconds,
                )
                response.raise_for_status()
                return response.json()
            except requests.RequestException as exc:
                last_error = exc
                status_code = getattr(getattr(exc, "response", None), "status_code", None)
                if status_code is not None and status_code not in {429, 500, 502, 503, 504}:
                    raise
                if attempt == len(delays):
                    raise
                time.sleep(delay)
        if last_error is not None:
            raise last_error
        raise RuntimeError("OpenRouter rerank request failed without a response")

    def health_check(self) -> dict[str, Any]:
        return self._request(query="health check", documents=["ok", "fine"])

    def rank_chunks(self, *, query: str, chunks: list[Chunk], intent: str) -> list[RankedChunk]:
        documents = [f"{chunk.title}\n{chunk.text}".strip() for chunk in chunks]
        response = self._request(query=query, documents=documents)
        return _rank_response_to_chunk_results(chunks, response)

    def rank_passages(self, *, query: str, passages: list[Passage], intent: str) -> list[RankedPassage]:
        documents = [f"{passage.title}\n{passage.text}".strip() for passage in passages]
        response = self._request(query=query, documents=documents)
        return _rank_response_to_passage_results(passages, response)


def _rank_response_to_chunk_results(chunks: list[Chunk], response: dict[str, Any]) -> list[RankedChunk]:
    ranked: list[RankedChunk] = []
    for rank, item in enumerate(response.get("results", [])):
        index = item["index"]
        ranked.append(RankedChunk(chunk=chunks[index], score=float(item["relevance_score"]), rank=rank))
    return ranked


def _rank_response_to_passage_results(passages: list[Passage], response: dict[str, Any]) -> list[RankedPassage]:
    ranked: list[RankedPassage] = []
    for rank, item in enumerate(response.get("results", [])):
        index = item["index"]
        ranked.append(RankedPassage(passage=passages[index], score=float(item["relevance_score"]), rank=rank))
    return ranked


def _trim_rerank_document(document: str) -> str:
    if len(document) <= _RERANK_MAX_INPUT_CHARS:
        return document
    return document[:_RERANK_MAX_INPUT_CHARS]


def make_pipeline(
    *,
    rerank_provider: str = "http",
    rerank_base_url: str | None = None,
    rerank_model: str | None = None,
    rerank_api_key: str | None = None,
    rerank_site_url: str | None = None,
    rerank_site_name: str | None = None,
    require_rerank_healthy: bool = False,
) -> CorePipeline:
    config = CorePipelineConfig()
    pipeline = CorePipeline(config=config)
    rerank_provider_normalized = rerank_provider.strip().lower()
    effective_rerank_base_url = _normalize_rerank_base_url(
        rerank_provider=rerank_provider_normalized,
        rerank_base_url=rerank_base_url,
    )
    if not effective_rerank_base_url and rerank_provider_normalized != "openrouter":
        return pipeline

    if rerank_provider_normalized == "openrouter":
        ranker = OpenRouterRerankRanker(
            api_key=rerank_api_key or _require_env("OPENROUTER_API_KEY"),
            model=rerank_model or "cohere/rerank-v3.5",
            base_url=effective_rerank_base_url or _DEFAULT_OPENROUTER_RERANK_BASE_URL,
            site_url=rerank_site_url,
            site_name=rerank_site_name,
        )
    else:
        ranker = HttpRerankRanker(effective_rerank_base_url or _DEFAULT_LOCAL_RERANK_BASE_URL)

    if require_rerank_healthy:
        _ = ranker.health_check()

    class _ChunkRanker(ChunkRanker):
        def rank(self, *, query: str, chunks: list[Chunk], intent: str):
            return ranker.rank_chunks(query=query, chunks=chunks, intent=intent)

    class _PassageRanker(PassageRanker):
        def rank(self, *, query: str, passages: list[Passage], intent: str):
            return ranker.rank_passages(query=query, passages=passages, intent=intent)

    pipeline.chunk_ranker = _ChunkRanker()
    pipeline.passage_ranker = _PassageRanker()
    return pipeline


def _require_env(name: str) -> str:
    value = os.environ.get(name)
    if not value:
        raise ValueError(f"{name} must be set")
    return value


def _normalize_rerank_base_url(*, rerank_provider: str, rerank_base_url: str | None) -> str | None:
    if rerank_provider == "openrouter":
        if not rerank_base_url or rerank_base_url == _DEFAULT_LOCAL_RERANK_BASE_URL:
            return _DEFAULT_OPENROUTER_RERANK_BASE_URL
        return rerank_base_url
    return rerank_base_url


def window_to_compressed_evidence(
    *,
    sample: dict[str, Any],
    window: dict[str, Any],
    mode: str,
    rerank_applied: bool,
    rerank_failed: bool = False,
    rerank_fail_open: bool = False,
    rerank_require_healthy: bool = False,
    rerank_health: str = "lexical",
) -> dict[str, Any]:
    trace = dict(window.get("trace") or {})
    provenance = []
    evidence_ids = []
    for item in window.get("items", []):
        evidence_id = f"{item['doc_id']}:{item['passage_id']}"
        evidence_ids.append(evidence_id)
        provenance.append(
            {
                "evidence_id": evidence_id,
                "doc_id": item["doc_id"],
                "passage_id": item["passage_id"],
                "title": item["title"],
                "text": item["passage_text"],
                "metadata": {
                    "chunk_metadata": item.get("chunk_metadata", {}),
                    "passage_metadata": item.get("passage_metadata", {}),
                    "user_metadata": item.get("user_metadata", {}),
                },
            }
        )
    retrieved_doc_ids = [item["chunk_id"] for item in trace.get("retrieved_doc_scores", [])]
    return {
        "contract_version": "compressed-evidence.v1",
        "query_id": sample.get("id", ""),
        "query": sample.get("query", ""),
        "mode": mode,
        "retrieved_doc_ids": retrieved_doc_ids,
        "evidence_ids": evidence_ids,
        "compressed_context": window.get("window_text", ""),
        "compressed_sentences": [item["passage_text"] for item in window.get("items", [])],
        "provenance": provenance,
        "trace": {
            **trace,
            "rerank_applied": rerank_applied,
            "rerank_failed": rerank_failed or bool(trace.get("rerank_failed", False)),
            "rerank_fail_open": rerank_fail_open,
            "rerank_require_healthy": rerank_require_healthy,
            "rerank_health": rerank_health,
        },
    }


def _sample_prediction(sample: dict[str, Any]) -> str:
    gold_answers = sample.get("gold_answers") or []
    if gold_answers:
        return str(gold_answers[0])
    gold_answer = sample.get("gold_answer")
    if gold_answer:
        return str(gold_answer)
    return sample.get("query", "")


def build_predictions(samples: list[dict[str, Any]]) -> list[dict[str, Any]]:
    rows = []
    for sample in samples:
        rows.append(
            {
                "query_id": sample.get("id", ""),
                "prediction": _sample_prediction(sample),
                "gold_answer": sample.get("gold_answer"),
                "gold_answers": sample.get("gold_answers", []),
            }
        )
    return rows


def build_link_level_judge_runner(
    *,
    provider: str = "ollama",
    base_url: str | None = None,
    model: str,
    timeout_seconds: float = 120.0,
    mode: str = "single",
    critic_provider: str | None = None,
    critic_base_url: str | None = None,
    critic_model: str | None = None,
    critic_timeout_seconds: float | None = None,
    api_key: str | None = None,
    critic_api_key: str | None = None,
    critic_system_prompt: str | None = None,
) -> LinkLevelJudgeRunner:
    return build_link_level_judge_runner_with_critic(
        provider=provider,
        base_url=base_url,
        model=model,
        timeout_seconds=timeout_seconds,
        mode=mode,
        critic_provider=critic_provider,
        critic_base_url=critic_base_url,
        critic_model=critic_model,
        critic_timeout_seconds=critic_timeout_seconds,
        api_key=api_key,
        critic_api_key=critic_api_key,
        critic_system_prompt=critic_system_prompt,
    )


def build_link_level_judge_runner_with_critic(
    *,
    provider: str = "ollama",
    base_url: str | None = None,
    model: str,
    timeout_seconds: float = 120.0,
    mode: str = "single",
    critic_provider: str | None = None,
    critic_base_url: str | None = None,
    critic_model: str | None = None,
    critic_timeout_seconds: float | None = None,
    api_key: str | None = None,
    critic_api_key: str | None = None,
    critic_system_prompt: str | None = None,
) -> LinkLevelJudgeRunner:
    primary = _build_link_level_judge_evaluator(
        provider=provider,
        base_url=base_url,
        model=model,
        timeout_seconds=timeout_seconds,
        api_key=api_key,
    )
    if mode.strip().lower() != "two-pass":
        return LinkLevelJudgeRunner(evaluator=primary)

    critic_provider_normalized = (critic_provider or "deepseek").strip().lower()
    if critic_model is None:
        critic_model = "deepseek-chat" if critic_provider_normalized == "deepseek" else model
    critic_timeout = critic_timeout_seconds if critic_timeout_seconds is not None else timeout_seconds
    critic = _build_link_level_judge_evaluator(
        provider=critic_provider_normalized,
        base_url=critic_base_url,
        model=critic_model,
        timeout_seconds=critic_timeout,
        api_key=critic_api_key,
        system_prompt=critic_system_prompt or _DEFAULT_TWO_PASS_CRITIC_PROMPT,
    )
    return TwoPassLinkLevelJudgeRunner(primary_evaluator=primary, critic_evaluator=critic)


def _build_link_level_judge_evaluator(
    *,
    provider: str,
    base_url: str | None,
    model: str,
    timeout_seconds: float,
    api_key: str | None = None,
    system_prompt: str | None = None,
) -> OpenAICompatibleLinkLevelJudgeEvaluator:
    provider_normalized = provider.strip().lower()
    if provider_normalized == "ollama":
        evaluator = OllamaLinkLevelJudgeEvaluator(
            base_url=base_url or "http://127.0.0.1:11434",
            model=model,
            timeout_seconds=timeout_seconds,
            system_prompt=system_prompt,
        )
    elif provider_normalized == "openrouter":
        evaluator = OpenRouterLinkLevelJudgeEvaluator(
            base_url=base_url or "https://openrouter.ai/api/v1",
            model=model,
            timeout_seconds=timeout_seconds,
            api_key=api_key,
            system_prompt=system_prompt,
        )
    elif provider_normalized == "deepseek":
        evaluator = DeepSeekLinkLevelJudgeEvaluator(
            base_url=base_url or "https://api.deepseek.com",
            model=model,
            timeout_seconds=timeout_seconds,
            api_key=api_key,
            system_prompt=system_prompt,
        )
    else:
        raise ValueError("llm judge provider must be 'ollama', 'openrouter', or 'deepseek'")
    return evaluator


def exact_match(prediction: str, gold_answers: list[str]) -> bool:
    normalized_prediction = prediction.strip().lower()
    return any(normalized_prediction == answer.strip().lower() for answer in gold_answers if answer)


def summarize_predictions(samples: list[dict[str, Any]], predictions: list[dict[str, Any]]) -> dict[str, Any]:
    sample_by_id = {sample.get("id", ""): sample for sample in samples}
    correct = 0
    for prediction in predictions:
        sample = sample_by_id.get(prediction["query_id"], {})
        gold_answers = sample.get("gold_answers") or ([sample.get("gold_answer")] if sample.get("gold_answer") else [])
        if exact_match(prediction.get("prediction", ""), [str(answer) for answer in gold_answers if answer]):
            correct += 1
    total = len(predictions)
    return {
        "sample_count": total,
        "exact_match": (correct / total) if total else 0.0,
        "correct": correct,
    }
