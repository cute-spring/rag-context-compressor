from __future__ import annotations

from dataclasses import dataclass
import json
from typing import Any
from urllib import request


@dataclass(slots=True)
class RerankServiceResult:
    index: int
    score: float
    text: str


class RerankServiceClient:
    """HTTP client for an external rerank REST service."""

    def __init__(
        self,
        *,
        base_url: str = "http://127.0.0.1:8009",
        timeout: float = 30.0,
    ) -> None:
        self.base_url = base_url.rstrip("/")
        self.timeout = timeout

    def rerank(self, *, query: str, documents: list[str]) -> list[RerankServiceResult]:
        payload = json.dumps(
            {
                "query": query,
                "documents": documents,
            },
            ensure_ascii=False,
        ).encode("utf-8")
        req = request.Request(
            f"{self.base_url}/rerank",
            data=payload,
            headers={
                "Content-Type": "application/json",
                "Accept": "application/json",
            },
            method="POST",
        )
        with request.urlopen(req, timeout=self.timeout) as response:
            body = response.read().decode("utf-8")
        return _parse_rerank_payload(json.loads(body), documents)


def _parse_rerank_payload(
    payload: Any,
    documents: list[str],
) -> list[RerankServiceResult]:
    results: list[RerankServiceResult] = []

    if isinstance(payload, list):
        if all(isinstance(item, (int, float)) for item in payload):
            results = [
                RerankServiceResult(index=index, score=float(score), text=documents[index])
                for index, score in enumerate(payload)
                if index < len(documents)
            ]
        elif all(isinstance(item, dict) for item in payload):
            results = _parse_result_objects(payload, documents)
    elif isinstance(payload, dict):
        for key in ("results", "data", "scores"):
            value = payload.get(key)
            if value is None:
                continue
            if key == "scores" and isinstance(value, list) and all(
                isinstance(item, (int, float)) for item in value
            ):
                results = [
                    RerankServiceResult(index=index, score=float(score), text=documents[index])
                    for index, score in enumerate(value)
                    if index < len(documents)
                ]
            elif isinstance(value, list) and all(isinstance(item, dict) for item in value):
                results = _parse_result_objects(value, documents)
            if results:
                break

    if not results:
        raise ValueError("Unsupported rerank response format")

    return sorted(results, key=lambda item: item.score, reverse=True)


def _parse_result_objects(
    items: list[dict[str, Any]],
    documents: list[str],
) -> list[RerankServiceResult]:
    parsed: list[RerankServiceResult] = []
    for index, item in enumerate(items):
        candidate_index = item.get("index", item.get("document_index", index))
        if not isinstance(candidate_index, int) or candidate_index >= len(documents):
            continue
        score = item.get("score", item.get("relevance_score"))
        if score is None:
            continue
        parsed.append(
            RerankServiceResult(
                index=candidate_index,
                score=float(score),
                text=documents[candidate_index],
            )
        )
    return parsed
