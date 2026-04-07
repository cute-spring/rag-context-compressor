"""Evaluation payloads for LLM-assisted parameter tuning."""

from __future__ import annotations

import json
import os
from dataclasses import asdict, dataclass, field, is_dataclass
from typing import Any
import time
from urllib import request

try:  # pragma: no cover - import guard for environments without the SDK installed yet.
    from openai import APIConnectionError, APIStatusError, APITimeoutError, OpenAI, RateLimitError
except ImportError:  # pragma: no cover - exercised only when the optional dependency is absent.
    OpenAI = None  # type: ignore[assignment]
    APIConnectionError = APIStatusError = APITimeoutError = RateLimitError = None  # type: ignore[assignment]

from ..core.types import Chunk


@dataclass(slots=True)
class EvaluationRecommendation:
    should_adjust: bool
    reason: str
    suggested_relevance_threshold: float | None = None
    suggested_window_cap: int | None = None
    suggested_neighbor_window: int | None = None
    notes: dict[str, Any] = field(default_factory=dict)


class EvaluationPayloadBuilder:
    """Bundle raw inputs and filtered outputs for external evaluation."""

    def build(
        self,
        *,
        query: str,
        query_id: str,
        chunks: list[Chunk],
        answer_window: dict[str, Any],
    ) -> dict[str, Any]:
        trace = dict(answer_window.get("trace") or {})
        return {
            "query_id": query_id,
            "query": query,
            "raw": {
                "chunks": [asdict(chunk) for chunk in chunks],
            },
            "filtered": dict(answer_window),
            "filter_audit": dict(trace.get("filter_audit", {})),
            "judge": {
                "status": trace.get("judge_status"),
                "result": trace.get("judge_result"),
                "reason": trace.get("judge_reason"),
            },
            "analysis_focus": [
                "filter_precision",
                "noise_reduction",
                "key_evidence_preservation",
                "threshold_tuning",
                "neighbor_expansion_fit",
            ],
        }


@dataclass(slots=True)
class LinkLevelJudgeReport:
    overall_score: float
    coverage_score: float
    noise_reduction_score: float
    faithfulness_score: float
    compression_quality_score: float
    keep_critical_info: bool
    missing_critical_info: list[str] = field(default_factory=list)
    extra_noise_found: list[str] = field(default_factory=list)
    step_by_step_assessment: list[dict[str, Any]] = field(default_factory=list)
    suggestions: list[str] = field(default_factory=list)
    is_good_enough: bool = False
    needs_adjustment: bool = False
    decision: str = "keep"
    adjustment_summary: str = ""
    dimension_recommendations: list[dict[str, Any]] = field(default_factory=list)
    parameter_adjustments: list[dict[str, Any]] = field(default_factory=list)
    reason: str = ""
    notes: dict[str, Any] = field(default_factory=dict)


@dataclass(slots=True)
class LinkLevelJudgeEvaluationResult:
    report: LinkLevelJudgeReport
    provider: str = ""
    model: str = ""
    reasoning: str = ""
    reasoning_details: Any = None
    raw_response: dict[str, Any] = field(default_factory=dict)
    normalized_payload: dict[str, Any] = field(default_factory=dict)


@dataclass(slots=True)
class LinkLevelJudgeDimensionRecommendation:
    dimension: str
    status: str
    issue: str
    suggested_adjustment: str
    target_parameters: list[str] = field(default_factory=list)
    expected_effect: str = ""
    priority: str = "medium"
    confidence: float | None = None


@dataclass(slots=True)
class LinkLevelJudgeParameterAdjustment:
    parameter: str
    direction: str
    suggestion: str
    rationale: str
    expected_effect: str = ""
    priority: str = "medium"
    confidence: float | None = None


class LinkLevelEvaluationPayloadBuilder:
    """Build the full chain-level payload that the judge will review."""

    def build(
        self,
        *,
        query: str,
        query_id: str,
        chunks: list[Chunk],
        answer_window: dict[str, Any],
        sample: dict[str, Any] | None = None,
        baseline_window: dict[str, Any] | None = None,
        compressed_evidence: dict[str, Any] | None = None,
        prior_judge: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        trace = dict(answer_window.get("trace") or {})
        payload: dict[str, Any] = {
            "query_id": query_id,
            "query": query,
            "sample": _compact_sample(sample or {}),
            "raw": {
                "chunks": [_compact_chunk(chunk) for chunk in chunks],
            },
            "pipeline": {
                "answer_window": _compact_window(answer_window),
                "trace": _compact_trace(trace),
                "filter_audit": dict(trace.get("filter_audit", {})),
                "retrieved_doc_scores": list(trace.get("retrieved_doc_scores", [])),
                "ranked_passage_scores": list(trace.get("ranked_passage_scores", [])),
            },
            "gold": {
                "answer": (sample or {}).get("gold_answer"),
                "answers": list((sample or {}).get("gold_answers", []) or []),
                "evidence": list((sample or {}).get("gold_evidence", []) or []),
            },
            "analysis_focus": [
                "coverage",
                "noise_reduction",
                "faithfulness",
                "compression_quality",
                "constraint_preservation",
            ],
        }
        if baseline_window is not None:
            payload["baseline_window"] = _compact_window(baseline_window)
        if compressed_evidence is not None:
            payload["compressed_evidence"] = _compact_compressed_evidence(compressed_evidence)
        if prior_judge is not None:
            payload["prior_judge"] = dict(prior_judge)
        return payload


class OllamaLinkLevelJudgeEvaluator:
    """Call a local Ollama chat model and parse a strict JSON scorecard."""

    def __init__(
        self,
        *,
        base_url: str,
        model: str,
        timeout_seconds: float = 120.0,
        system_prompt: str | None = None,
    ) -> None:
        self.base_url = base_url.rstrip("/")
        self.model = model
        self.timeout_seconds = timeout_seconds
        self.system_prompt = system_prompt or _DEFAULT_LINK_LEVEL_JUDGE_PROMPT

    def evaluate(self, payload: dict[str, Any]) -> LinkLevelJudgeReport:
        body = {
            "model": self.model,
            "messages": [
                {"role": "system", "content": self.system_prompt},
                {"role": "user", "content": json.dumps(payload, ensure_ascii=False)},
            ],
            "stream": False,
            "format": _LINK_LEVEL_JUDGE_JSON_SCHEMA,
            "options": {
                "temperature": 0,
                # Judge scorecards can be fairly long in two-pass mode, so give the
                # model enough room to emit a complete JSON object without truncation.
                "num_predict": 2048,
            },
        }
        req = request.Request(
            f"{self.base_url}/api/chat",
            data=json.dumps(body, ensure_ascii=False).encode("utf-8"),
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        with request.urlopen(req, timeout=self.timeout_seconds) as response:
            raw_response = json.loads(response.read().decode("utf-8"))
        content = OllamaLinkLevelJudgeEvaluator._extract_content(raw_response)
        parsed = OllamaLinkLevelJudgeEvaluator._parse_json(content)
        reasoning = _extract_openai_reasoning(raw_response)
        normalized = _normalize_link_level_judge_payload(parsed, reasoning=reasoning)
        return OllamaLinkLevelJudgeEvaluator._to_report(normalized)

    @staticmethod
    def _extract_content(raw_response: dict[str, Any]) -> str:
        if "message" in raw_response and isinstance(raw_response["message"], dict):
            content = raw_response["message"].get("content")
            if isinstance(content, str):
                return content
        choices = raw_response.get("choices") or []
        if choices:
            message = choices[0].get("message") or {}
            content = message.get("content")
            if isinstance(content, str):
                return content
        raise ValueError("LLM response did not contain message content")

    @staticmethod
    def _parse_json(content: str) -> dict[str, Any]:
        text = content.strip()
        if text.startswith("```"):
            text = text.strip("`")
            if text.startswith("json"):
                text = text[4:]
        text = text.strip()
        return json.loads(text)

    @staticmethod
    def _to_report(data: dict[str, Any]) -> LinkLevelJudgeReport:
        return LinkLevelJudgeReport(
            overall_score=float(data["overall_score"]),
            coverage_score=float(data["coverage_score"]),
            noise_reduction_score=float(data["noise_reduction_score"]),
            faithfulness_score=float(data["faithfulness_score"]),
            compression_quality_score=float(data["compression_quality_score"]),
            keep_critical_info=_coerce_bool(data.get("keep_critical_info")),
            missing_critical_info=_coerce_str_list(data.get("missing_critical_info")),
            extra_noise_found=_coerce_str_list(data.get("extra_noise_found")),
            step_by_step_assessment=_coerce_dict_list(data.get("step_by_step_assessment")),
            suggestions=_coerce_str_list(data.get("suggestions")),
            is_good_enough=_coerce_bool(data.get("is_good_enough")),
            needs_adjustment=_coerce_bool(data.get("needs_adjustment")),
            decision=str(data.get("decision", "keep")),
            adjustment_summary=str(data.get("adjustment_summary", "")),
            dimension_recommendations=_coerce_dimension_recommendations(data.get("dimension_recommendations")),
            parameter_adjustments=_coerce_parameter_adjustments(data.get("parameter_adjustments")),
            reason=str(data.get("reason", "")),
            notes=dict(data.get("notes", {})) if isinstance(data.get("notes"), dict) else {"value": data.get("notes")},
        )


class LinkLevelJudgeRunner:
    """Send a chain-level payload to an evaluator and serialize the result."""

    def __init__(
        self,
        *,
        evaluator: Any,
        payload_builder: LinkLevelEvaluationPayloadBuilder | None = None,
    ) -> None:
        self.evaluator = evaluator
        self.payload_builder = payload_builder or LinkLevelEvaluationPayloadBuilder()

    def run(
        self,
        *,
        query: str,
        query_id: str,
        chunks: list[Chunk],
        answer_window: dict[str, Any],
        sample: dict[str, Any] | None = None,
        baseline_window: dict[str, Any] | None = None,
        compressed_evidence: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        payload = self.payload_builder.build(
            query=query,
            query_id=query_id,
            chunks=chunks,
            answer_window=answer_window,
            sample=sample,
            baseline_window=baseline_window,
            compressed_evidence=compressed_evidence,
        )
        evaluation = self._evaluate(payload)
        result = {
            "payload": payload,
            "report": self._serialize_report(evaluation.report),
        }
        result["evaluation"] = self._serialize_evaluation(evaluation)
        return result

    def _evaluate(self, payload: dict[str, Any]) -> LinkLevelJudgeEvaluationResult:
        if hasattr(self.evaluator, "evaluate_with_metadata"):
            evaluation = self.evaluator.evaluate_with_metadata(payload)
            if isinstance(evaluation, LinkLevelJudgeEvaluationResult):
                return evaluation
            if isinstance(evaluation, dict) and "report" in evaluation:
                return LinkLevelJudgeEvaluationResult(
                    report=self._coerce_report(evaluation["report"]),
                    provider=str(evaluation.get("provider", "")),
                    model=str(evaluation.get("model", "")),
                    reasoning=str(evaluation.get("reasoning", "")),
                    reasoning_details=evaluation.get("reasoning_details"),
                    raw_response=dict(evaluation.get("raw_response", {})),
                    normalized_payload=dict(evaluation.get("normalized_payload", {})),
                )
            if isinstance(evaluation, LinkLevelJudgeReport):
                return LinkLevelJudgeEvaluationResult(report=evaluation)
            raise TypeError("evaluate_with_metadata must return a LinkLevelJudgeEvaluationResult or dict")
        report = self.evaluator.evaluate(payload)
        return LinkLevelJudgeEvaluationResult(report=self._coerce_report(report))

    @staticmethod
    def _serialize_report(report: Any) -> dict[str, Any]:
        if is_dataclass(report):
            return asdict(report)
        if isinstance(report, dict):
            return dict(report)
        raise TypeError("evaluator must return a LinkLevelJudgeReport or dict")

    @staticmethod
    def _coerce_report(report: Any) -> LinkLevelJudgeReport:
        if isinstance(report, LinkLevelJudgeReport):
            return report
        if is_dataclass(report):
            return LinkLevelJudgeReport(**asdict(report))
        if isinstance(report, dict):
            return LinkLevelJudgeReport(**report)
        raise TypeError("report must be a LinkLevelJudgeReport or dict")

    @staticmethod
    def _serialize_evaluation(evaluation: LinkLevelJudgeEvaluationResult) -> dict[str, Any]:
        return {
            "provider": evaluation.provider,
            "model": evaluation.model,
            "reasoning": evaluation.reasoning,
            "reasoning_details": evaluation.reasoning_details,
            "raw_response": evaluation.raw_response,
            "normalized_payload": evaluation.normalized_payload,
            "report": LinkLevelJudgeRunner._serialize_report(evaluation.report),
        }


class TwoPassLinkLevelJudgeRunner:
    """Run an initial judge and a separate critic pass, then keep both."""

    def __init__(
        self,
        *,
        primary_evaluator: Any,
        critic_evaluator: Any,
        payload_builder: LinkLevelEvaluationPayloadBuilder | None = None,
    ) -> None:
        self.primary_evaluator = primary_evaluator
        self.critic_evaluator = critic_evaluator
        self.payload_builder = payload_builder or LinkLevelEvaluationPayloadBuilder()

    def run(
        self,
        *,
        query: str,
        query_id: str,
        chunks: list[Chunk],
        answer_window: dict[str, Any],
        sample: dict[str, Any] | None = None,
        baseline_window: dict[str, Any] | None = None,
        compressed_evidence: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        payload = self.payload_builder.build(
            query=query,
            query_id=query_id,
            chunks=chunks,
            answer_window=answer_window,
            sample=sample,
            baseline_window=baseline_window,
            compressed_evidence=compressed_evidence,
        )
        primary = self._evaluate(self.primary_evaluator, payload)
        critic_payload = dict(payload)
        critic_payload["prior_judge"] = {
            "stage": "initial",
            "provider": primary.provider,
            "model": primary.model,
            "reasoning": primary.reasoning,
            "reasoning_details": primary.reasoning_details,
            "report": LinkLevelJudgeRunner._serialize_report(primary.report),
        }
        critic = self._evaluate(self.critic_evaluator, critic_payload)
        return {
            "payload": payload,
            "report": LinkLevelJudgeRunner._serialize_report(critic.report),
            "passes": {
                "initial": self._serialize_evaluation(primary),
                "critic": self._serialize_evaluation(critic),
            },
        }

    @staticmethod
    def _evaluate(evaluator: Any, payload: dict[str, Any]) -> LinkLevelJudgeEvaluationResult:
        if hasattr(evaluator, "evaluate_with_metadata"):
            evaluation = evaluator.evaluate_with_metadata(payload)
            if isinstance(evaluation, LinkLevelJudgeEvaluationResult):
                return evaluation
            if isinstance(evaluation, dict) and "report" in evaluation:
                report = evaluation["report"]
                if isinstance(report, LinkLevelJudgeReport):
                    coerced = report
                elif is_dataclass(report):
                    coerced = LinkLevelJudgeReport(**asdict(report))
                elif isinstance(report, dict):
                    coerced = LinkLevelJudgeReport(**report)
                else:
                    raise TypeError("report must be a LinkLevelJudgeReport or dict")
                return LinkLevelJudgeEvaluationResult(
                    report=coerced,
                    provider=str(evaluation.get("provider", "")),
                    model=str(evaluation.get("model", "")),
                    reasoning=str(evaluation.get("reasoning", "")),
                    reasoning_details=evaluation.get("reasoning_details"),
                    raw_response=dict(evaluation.get("raw_response", {})),
                    normalized_payload=dict(evaluation.get("normalized_payload", {})),
                )
            if isinstance(evaluation, LinkLevelJudgeReport):
                return LinkLevelJudgeEvaluationResult(report=evaluation)
            raise TypeError("evaluate_with_metadata must return a LinkLevelJudgeEvaluationResult or dict")
        report = evaluator.evaluate(payload)
        if isinstance(report, LinkLevelJudgeReport):
            return LinkLevelJudgeEvaluationResult(report=report)
        if is_dataclass(report):
            return LinkLevelJudgeEvaluationResult(report=LinkLevelJudgeReport(**asdict(report)))
        if isinstance(report, dict):
            return LinkLevelJudgeEvaluationResult(report=LinkLevelJudgeReport(**report))
        raise TypeError("evaluator must return a LinkLevelJudgeReport or dict")

    @staticmethod
    def _serialize_evaluation(evaluation: LinkLevelJudgeEvaluationResult) -> dict[str, Any]:
        return {
            "provider": evaluation.provider,
            "model": evaluation.model,
            "reasoning": evaluation.reasoning,
            "reasoning_details": evaluation.reasoning_details,
            "raw_response": evaluation.raw_response,
            "normalized_payload": evaluation.normalized_payload,
            "report": LinkLevelJudgeRunner._serialize_report(evaluation.report),
        }


class OpenAICompatibleLinkLevelJudgeEvaluator:
    """Call an OpenAI-compatible API and parse a JSON scorecard."""

    provider_name = "openai-compatible"
    api_key_env = ""

    def __init__(
        self,
        *,
        model: str,
        api_key: str | None = None,
        base_url: str,
        timeout_seconds: float = 120.0,
        system_prompt: str | None = None,
    ) -> None:
        self.model = model
        self.base_url = base_url.rstrip("/")
        self.timeout_seconds = timeout_seconds
        self.api_key = api_key or (os.environ.get(self.api_key_env) if self.api_key_env else None)
        if not self.api_key:
            raise ValueError(f"{self.api_key_env} is required for {self.__class__.__name__}")
        self.system_prompt = system_prompt or _DEFAULT_LINK_LEVEL_JUDGE_PROMPT
        if OpenAI is None:
            raise ImportError("openai is required to use OpenAI-compatible judges")
        self.client = OpenAI(api_key=self.api_key, base_url=self.base_url, timeout=self.timeout_seconds)

    def evaluate_with_metadata(self, payload: dict[str, Any]) -> LinkLevelJudgeEvaluationResult:
        response = self._create_completion(
            model=self.model,
            messages=[
                {"role": "system", "content": self.system_prompt},
                {"role": "user", "content": json.dumps(payload, ensure_ascii=False)},
            ],
            extra_body={"reasoning": {"enabled": True}},
            response_format={"type": "json_object"},
            temperature=0,
            max_tokens=2048,
        )
        raw_response = _response_to_dict(response)
        content = _extract_openai_content(raw_response)
        parsed = OllamaLinkLevelJudgeEvaluator._parse_json(content)
        reasoning = _extract_openai_reasoning(raw_response)
        reasoning_details = _extract_openai_reasoning_details(raw_response)
        normalized = _normalize_link_level_judge_payload(parsed, reasoning=reasoning)
        report = OllamaLinkLevelJudgeEvaluator._to_report(normalized)
        return LinkLevelJudgeEvaluationResult(
            report=report,
            provider=self.provider_name,
            model=self.model,
            reasoning=reasoning or "",
            reasoning_details=reasoning_details,
            raw_response=raw_response,
            normalized_payload=normalized,
        )

    def evaluate(self, payload: dict[str, Any]) -> LinkLevelJudgeReport:
        return self.evaluate_with_metadata(payload).report

    def _create_completion(self, **kwargs: Any) -> Any:
        retry_errors = tuple(
            error for error in (RateLimitError, APIStatusError, APITimeoutError, APIConnectionError) if error is not None
        )
        delays = [1.5, 4.0, 8.0]
        last_error: Exception | None = None
        for attempt, delay in enumerate(delays, start=1):
            try:
                return self.client.chat.completions.create(**kwargs)
            except retry_errors as exc:  # type: ignore[misc]
                last_error = exc
                status_code = getattr(exc, "status_code", None)
                if status_code not in {429, 500, 502, 503, 504} or attempt == len(delays):
                    raise
                time.sleep(delay)
            except Exception:
                raise
        if last_error is not None:
            raise last_error
        raise RuntimeError("OpenAI-compatible request failed without a response")


class OpenRouterLinkLevelJudgeEvaluator(OpenAICompatibleLinkLevelJudgeEvaluator):
    """OpenRouter judge built on the OpenAI SDK."""

    provider_name = "openrouter"
    api_key_env = "OPENROUTER_API_KEY"

    def __init__(
        self,
        *,
        model: str,
        api_key: str | None = None,
        base_url: str = "https://openrouter.ai/api/v1",
        timeout_seconds: float = 120.0,
        system_prompt: str | None = None,
    ) -> None:
        super().__init__(
            model=model,
            api_key=api_key,
            base_url=base_url,
            timeout_seconds=timeout_seconds,
            system_prompt=system_prompt,
        )


class DeepSeekLinkLevelJudgeEvaluator(OpenAICompatibleLinkLevelJudgeEvaluator):
    """DeepSeek critic judge built on the OpenAI SDK."""

    provider_name = "deepseek"
    api_key_env = "DEEPSEEK_API_KEY"

    def __init__(
        self,
        *,
        model: str,
        api_key: str | None = None,
        base_url: str = "https://api.deepseek.com",
        timeout_seconds: float = 120.0,
        system_prompt: str | None = None,
    ) -> None:
        super().__init__(
            model=model,
            api_key=api_key,
            base_url=base_url,
            timeout_seconds=timeout_seconds,
            system_prompt=system_prompt,
        )


class EvaluationTuningRunner:
    """Send a structured payload to an external evaluator and return suggestions."""

    def __init__(self, *, evaluator: Any, payload_builder: EvaluationPayloadBuilder | None = None) -> None:
        self.evaluator = evaluator
        self.payload_builder = payload_builder or EvaluationPayloadBuilder()

    def run(
        self,
        *,
        query: str,
        query_id: str,
        chunks: list[Chunk],
        answer_window: dict[str, Any],
    ) -> dict[str, Any]:
        payload = self.payload_builder.build(
            query=query,
            query_id=query_id,
            chunks=chunks,
            answer_window=answer_window,
        )
        recommendation = self.evaluator.evaluate(payload)
        return {
            "payload": payload,
            "recommendation": self._serialize_recommendation(recommendation),
        }

    @staticmethod
    def _serialize_recommendation(recommendation: Any) -> dict[str, Any]:
        if is_dataclass(recommendation):
            return asdict(recommendation)
        if isinstance(recommendation, dict):
            return dict(recommendation)
        raise TypeError("evaluator must return an EvaluationRecommendation or dict")


_DEFAULT_LINK_LEVEL_JUDGE_PROMPT = """You are evaluating a retrieval post-processing chain.

Do not answer the original query. Judge the chain itself.
Score whether the optimized window preserves critical information, removes noise, and stays faithful to the source material.
Return only the schema-matching JSON object. No wrapper keys, no markdown, no commentary."""

_DEFAULT_TWO_PASS_CRITIC_PROMPT = """You are the second-pass critic for a retrieval post-processing chain.

Review the first-pass judge result together with the full payload.
Your job is to decide whether the first-pass output is already good enough or whether it still needs adjustment.
If there is room for improvement, give standardized tuning advice by dimension:
- coverage: preserve missing critical evidence
- noise_reduction: remove irrelevant or duplicated content
- faithfulness: avoid paraphrase drift or unsupported additions
- compression_quality: balance completeness and compactness
- threshold_tuning: adjust relevance thresholds if recall or precision is off
- neighbor_expansion: widen or shrink context expansion if needed

Return only JSON.
Use this structure:
{
  "overall_score": 0-10,
  "coverage_score": 0-10,
  "noise_reduction_score": 0-10,
  "faithfulness_score": 0-10,
  "compression_quality_score": 0-10,
  "keep_critical_info": true/false,
  "missing_critical_info": [],
  "extra_noise_found": [],
  "step_by_step_assessment": [],
  "suggestions": [],
  "is_good_enough": true/false,
  "needs_adjustment": true/false,
  "decision": "keep" | "tune" | "investigate",
  "adjustment_summary": "short summary",
  "dimension_recommendations": [
    {
      "dimension": "coverage",
      "status": "ok" | "needs_adjustment",
      "issue": "what is wrong, if anything",
      "suggested_adjustment": "what to change",
      "target_parameters": ["relevance_threshold", "neighbor_window", "window_cap"],
      "expected_effect": "what this change should improve",
      "priority": "low" | "medium" | "high",
      "confidence": 0.0-1.0
    }
  ],
  "parameter_adjustments": [
    {
      "parameter": "relevance_threshold",
      "direction": "increase" | "decrease" | "keep",
      "suggestion": "specific adjustment",
      "rationale": "why",
      "expected_effect": "expected result",
      "priority": "low" | "medium" | "high",
      "confidence": 0.0-1.0
    }
  ],
  "reason": "brief rationale",
  "notes": {}
}

If everything is already good enough, set is_good_enough=true, needs_adjustment=false, decision="keep", and leave recommendations empty or mark them ok."""

_LINK_LEVEL_JUDGE_JSON_SCHEMA = {
    "type": "object",
    "properties": {
        "overall_score": {"type": "number"},
        "coverage_score": {"type": "number"},
        "noise_reduction_score": {"type": "number"},
        "faithfulness_score": {"type": "number"},
        "compression_quality_score": {"type": "number"},
        "keep_critical_info": {"type": "boolean"},
        "missing_critical_info": {"type": "array", "items": {"type": "string"}},
        "extra_noise_found": {"type": "array", "items": {"type": "string"}},
        "step_by_step_assessment": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "step": {"type": "string"},
                    "score": {"type": "number"},
                    "comment": {"type": "string"},
                },
                "required": ["step", "score", "comment"],
                "additionalProperties": True,
            },
        },
        "suggestions": {"type": "array", "items": {"type": "string"}},
        "is_good_enough": {"type": "boolean"},
        "needs_adjustment": {"type": "boolean"},
        "decision": {"type": "string"},
        "adjustment_summary": {"type": "string"},
        "dimension_recommendations": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "dimension": {"type": "string"},
                    "status": {"type": "string"},
                    "issue": {"type": "string"},
                    "suggested_adjustment": {"type": "string"},
                    "target_parameters": {"type": "array", "items": {"type": "string"}},
                    "expected_effect": {"type": "string"},
                    "priority": {"type": "string"},
                    "confidence": {"type": "number"},
                },
                "required": [
                    "dimension",
                    "status",
                    "issue",
                    "suggested_adjustment",
                    "target_parameters",
                    "expected_effect",
                    "priority",
                ],
                "additionalProperties": True,
            },
        },
        "parameter_adjustments": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "parameter": {"type": "string"},
                    "direction": {"type": "string"},
                    "suggestion": {"type": "string"},
                    "rationale": {"type": "string"},
                    "expected_effect": {"type": "string"},
                    "priority": {"type": "string"},
                    "confidence": {"type": "number"},
                },
                "required": ["parameter", "direction", "suggestion", "rationale", "expected_effect", "priority"],
                "additionalProperties": True,
            },
        },
        "reason": {"type": "string"},
        "notes": {"type": "object"},
    },
    "required": [
        "overall_score",
        "coverage_score",
        "noise_reduction_score",
        "faithfulness_score",
        "compression_quality_score",
        "keep_critical_info",
        "missing_critical_info",
        "extra_noise_found",
        "step_by_step_assessment",
        "suggestions",
        "reason",
        "notes",
    ],
    "additionalProperties": False,
}


def _compact_text(value: Any, limit: int = 800) -> str:
    text = "" if value is None else str(value)
    if len(text) <= limit:
        return text
    return text[: max(0, limit - 3)].rstrip() + "..."


def _compact_chunk(chunk: Chunk) -> dict[str, Any]:
    data = asdict(chunk)
    data["text"] = _compact_text(data.get("text"), 600)
    return data


def _compact_window(window: dict[str, Any]) -> dict[str, Any]:
    compact = {
        "contract_version": window.get("contract_version"),
        "query_id": window.get("query_id"),
        "query": window.get("query"),
        "intent": window.get("intent"),
        "window_mode": window.get("window_mode"),
        "window_text": _compact_text(window.get("window_text"), 1200),
        "items": [],
        "trace": _compact_trace(dict(window.get("trace") or {})),
    }
    for item in window.get("items", []):
        compact["items"].append(
            {
                "item_id": item.get("item_id"),
                "doc_id": item.get("doc_id"),
                "chunk_id": item.get("chunk_id"),
                "passage_id": item.get("passage_id"),
                "title": item.get("title"),
                "passage_text": _compact_text(item.get("passage_text"), 400),
                "chunk_metadata": dict(item.get("chunk_metadata", {})),
                "passage_metadata": dict(item.get("passage_metadata", {})),
                "user_metadata": dict(item.get("user_metadata", {})),
            }
        )
    return compact


def _compact_compressed_evidence(evidence: dict[str, Any]) -> dict[str, Any]:
    compact = {
        "contract_version": evidence.get("contract_version"),
        "query_id": evidence.get("query_id"),
        "query": evidence.get("query"),
        "mode": evidence.get("mode"),
        "retrieved_doc_ids": list(evidence.get("retrieved_doc_ids", [])),
        "evidence_ids": list(evidence.get("evidence_ids", [])),
        "compressed_context": _compact_text(evidence.get("compressed_context"), 1200),
        "compressed_sentences": [_compact_text(sentence, 300) for sentence in evidence.get("compressed_sentences", [])],
        "provenance": [],
        "trace": _compact_trace(dict(evidence.get("trace") or {})),
    }
    for item in evidence.get("provenance", []):
        compact["provenance"].append(
            {
                "evidence_id": item.get("evidence_id"),
                "doc_id": item.get("doc_id"),
                "passage_id": item.get("passage_id"),
                "title": item.get("title"),
                "text": _compact_text(item.get("text"), 300),
                "metadata": dict(item.get("metadata", {})),
            }
        )
    return compact


def _compact_sample(sample: dict[str, Any]) -> dict[str, Any]:
    compact = {
        "id": sample.get("id"),
        "dataset": sample.get("dataset"),
        "query": sample.get("query"),
        "metadata": dict(sample.get("metadata", {})),
        "gold_answer": sample.get("gold_answer"),
        "gold_answers": list(sample.get("gold_answers", []) or []),
        "gold_evidence": [],
    }
    for evidence in sample.get("gold_evidence", []) or []:
        compact["gold_evidence"].append(
            {
                "doc_id": evidence.get("doc_id"),
                "passage_id": evidence.get("passage_id"),
                "text": _compact_text(evidence.get("text"), 300),
                "score": evidence.get("score"),
            }
        )
    return compact


def _compact_trace(trace: dict[str, Any]) -> dict[str, Any]:
    compact = dict(trace)
    if "filter_audit" in compact:
        audit = dict(compact["filter_audit"])
        if "chunk_reasons" in audit:
            audit["chunk_reasons"] = [
                {
                    "chunk_id": item.get("chunk_id"),
                    "score": item.get("score"),
                    "threshold": item.get("threshold"),
                    "reason": item.get("reason"),
                }
                for item in audit.get("chunk_reasons", [])
            ]
        if "passage_reasons" in audit:
            audit["passage_reasons"] = [
                {
                    "passage_id": item.get("passage_id"),
                    "score": item.get("score"),
                    "threshold": item.get("threshold"),
                    "reason": item.get("reason"),
                }
                for item in audit.get("passage_reasons", [])
            ]
        compact["filter_audit"] = audit
    return compact


def _coerce_str_list(value: Any) -> list[str]:
    if value is None:
        return []
    if isinstance(value, list):
        return [str(item) for item in value]
    if isinstance(value, tuple):
        return [str(item) for item in value]
    return [str(value)]


def _coerce_dict_list(value: Any) -> list[dict[str, Any]]:
    if value is None:
        return []
    if isinstance(value, list):
        return [dict(item) if isinstance(item, dict) else {"value": item} for item in value]
    if isinstance(value, tuple):
        return [dict(item) if isinstance(item, dict) else {"value": item} for item in value]
    if isinstance(value, dict):
        return [dict(value)]
    return [{"value": value}]


def _coerce_dimension_recommendations(value: Any) -> list[dict[str, Any]]:
    if value is None:
        return []
    items = value if isinstance(value, list) else [value]
    normalized: list[dict[str, Any]] = []
    for item in items:
        if isinstance(item, dict):
            normalized.append(
                {
                    "dimension": str(item.get("dimension", "")),
                    "status": str(item.get("status", "")),
                    "issue": str(item.get("issue", "")),
                    "suggested_adjustment": str(item.get("suggested_adjustment", "")),
                    "target_parameters": _coerce_str_list(item.get("target_parameters")),
                    "expected_effect": str(item.get("expected_effect", "")),
                    "priority": str(item.get("priority", "medium")),
                    "confidence": item.get("confidence"),
                }
            )
        else:
            normalized.append(
                {
                    "dimension": str(item),
                    "status": "unknown",
                    "issue": "",
                    "suggested_adjustment": "",
                    "target_parameters": [],
                    "expected_effect": "",
                    "priority": "medium",
                    "confidence": None,
                }
            )
    return normalized


def _coerce_parameter_adjustments(value: Any) -> list[dict[str, Any]]:
    if value is None:
        return []
    items = value if isinstance(value, list) else [value]
    normalized: list[dict[str, Any]] = []
    for item in items:
        if isinstance(item, dict):
            normalized.append(
                {
                    "parameter": str(item.get("parameter", "")),
                    "direction": str(item.get("direction", "")),
                    "suggestion": str(item.get("suggestion", "")),
                    "rationale": str(item.get("rationale", "")),
                    "expected_effect": str(item.get("expected_effect", "")),
                    "priority": str(item.get("priority", "medium")),
                    "confidence": item.get("confidence"),
                }
            )
        else:
            normalized.append(
                {
                    "parameter": str(item),
                    "direction": "keep",
                    "suggestion": "",
                    "rationale": "",
                    "expected_effect": "",
                    "priority": "medium",
                    "confidence": None,
                }
            )
    return normalized


def _coerce_bool(value: Any) -> bool:
    if isinstance(value, bool):
        return value
    if isinstance(value, str):
        return value.strip().lower() in {"true", "yes", "y", "1"}
    return bool(value)


def _response_to_dict(response: Any) -> dict[str, Any]:
    if isinstance(response, dict):
        return dict(response)
    if hasattr(response, "model_dump"):
        dumped = response.model_dump()
        if isinstance(dumped, dict):
            return dumped
    if is_dataclass(response):
        return asdict(response)
    raise TypeError("OpenAI response must be a dict-like object")


def _extract_openai_content(raw_response: dict[str, Any]) -> str:
    choices = raw_response.get("choices") or []
    if not choices:
        raise ValueError("LLM response did not contain choices")
    message = choices[0].get("message") or {}
    content = message.get("content")
    if isinstance(content, str):
        return content
    raise ValueError("LLM response did not contain message content")


def _extract_openai_reasoning(raw_response: dict[str, Any]) -> str | None:
    choices = raw_response.get("choices") or []
    if not choices:
        return None
    message = choices[0].get("message") or {}
    reasoning = message.get("reasoning")
    if isinstance(reasoning, str) and reasoning.strip():
        return reasoning.strip()
    reasoning_details = message.get("reasoning_details") or []
    if reasoning_details:
        first = reasoning_details[0]
        if isinstance(first, dict):
            text = first.get("text")
            if isinstance(text, str) and text.strip():
                return text.strip()
    return None


def _extract_openai_reasoning_details(raw_response: dict[str, Any]) -> Any:
    choices = raw_response.get("choices") or []
    if not choices:
        return None
    message = choices[0].get("message") or {}
    details = message.get("reasoning_details")
    if details is None:
        return None
    if isinstance(details, list):
        normalized: list[Any] = []
        for item in details:
            if isinstance(item, dict):
                normalized.append(dict(item))
            elif is_dataclass(item):
                normalized.append(asdict(item))
            else:
                normalized.append(item)
        return normalized
    if isinstance(details, dict):
        return dict(details)
    return details


def _normalize_link_level_judge_payload(data: dict[str, Any], reasoning: str | None = None) -> dict[str, Any]:
    required_fields = {
        "overall_score",
        "coverage_score",
        "noise_reduction_score",
        "faithfulness_score",
        "compression_quality_score",
        "keep_critical_info",
        "missing_critical_info",
        "extra_noise_found",
        "step_by_step_assessment",
        "suggestions",
        "reason",
        "notes",
    }
    if required_fields.issubset(data.keys()):
        normalized = dict(data)
        normalized.setdefault("is_good_enough", _coerce_bool(normalized.get("is_good_enough", normalized.get("overall_score", 0.0) >= 8.0)))
        normalized.setdefault("needs_adjustment", not _coerce_bool(normalized.get("is_good_enough")))
        normalized.setdefault("decision", "keep" if _coerce_bool(normalized.get("is_good_enough")) else "tune")
        normalized.setdefault("adjustment_summary", "")
        normalized.setdefault("dimension_recommendations", [])
        normalized.setdefault("parameter_adjustments", [])
        return normalized

    if "preserves_critical_information" in data or "removes_noise" in data or "faithful_to_source" in data:
        preserves = _coerce_bool(data.get("preserves_critical_information"))
        removes_noise = _coerce_bool(data.get("removes_noise"))
        faithful = _coerce_bool(data.get("faithful_to_source"))
        overall = data.get("overall_score", 0.0)
        try:
            overall_value = float(overall)
        except (TypeError, ValueError):
            overall_value = 0.0
        if 0.0 <= overall_value <= 1.0:
            overall_value *= 10.0
        if overall_value == 0.0:
            overall_value = round((preserves + removes_noise + faithful) / 3 * 10, 1)
        return {
            "overall_score": overall_value,
            "coverage_score": 10.0 if preserves else 0.0,
            "noise_reduction_score": 10.0 if removes_noise else 0.0,
            "faithfulness_score": 10.0 if faithful else 0.0,
            "compression_quality_score": overall_value,
            "keep_critical_info": preserves,
            "missing_critical_info": [] if preserves else ["critical information missing"],
            "extra_noise_found": [] if removes_noise else ["extra noise present"],
            "step_by_step_assessment": [
                {
                    "step": "coverage",
                    "score": 10.0 if preserves else 0.0,
                    "comment": "critical information preserved" if preserves else "critical information appears missing",
                },
                {
                    "step": "noise_reduction",
                    "score": 10.0 if removes_noise else 0.0,
                    "comment": "noise appears reduced" if removes_noise else "noise still present",
                },
                {
                    "step": "faithfulness",
                    "score": 10.0 if faithful else 0.0,
                    "comment": "content remains faithful to source" if faithful else "content may be unfaithful to source",
                },
            ],
            "suggestions": _coerce_str_list(data.get("suggestions")),
            "is_good_enough": preserves and removes_noise and faithful and overall_value >= 8.0,
            "needs_adjustment": not (preserves and removes_noise and faithful and overall_value >= 8.0),
            "decision": "keep" if preserves and removes_noise and faithful and overall_value >= 8.0 else "tune",
            "adjustment_summary": "" if preserves and removes_noise and faithful else "Preserve more evidence or reduce noise further.",
            "dimension_recommendations": [],
            "parameter_adjustments": [],
            "reason": reasoning or str(data.get("reasoning") or data.get("reason") or ""),
            "notes": {
                "provider_shape": "openrouter_simplified",
                "raw": dict(data),
            },
        }

    overall_value = data.get("overall_score", 0.0)
    try:
        overall = float(overall_value)
    except (TypeError, ValueError):
        overall = 0.0
    if 0.0 <= overall <= 1.0:
        overall *= 10.0
    if overall == 0.0:
        overall = 5.0
    return {
        "overall_score": overall,
        "coverage_score": float(data.get("coverage_score", overall)),
        "noise_reduction_score": float(data.get("noise_reduction_score", overall)),
        "faithfulness_score": float(data.get("faithfulness_score", overall)),
        "compression_quality_score": float(data.get("compression_quality_score", overall)),
        "keep_critical_info": _coerce_bool(data.get("keep_critical_info", True)),
        "missing_critical_info": _coerce_str_list(data.get("missing_critical_info")),
        "extra_noise_found": _coerce_str_list(data.get("extra_noise_found")),
        "step_by_step_assessment": _coerce_dict_list(data.get("step_by_step_assessment")),
        "suggestions": _coerce_str_list(data.get("suggestions")),
        "is_good_enough": _coerce_bool(data.get("is_good_enough", overall >= 8.0)),
        "needs_adjustment": _coerce_bool(data.get("needs_adjustment", overall < 8.0)),
        "decision": str(data.get("decision", "keep" if overall >= 8.0 else "tune")),
        "adjustment_summary": str(data.get("adjustment_summary", "")),
        "dimension_recommendations": _coerce_dimension_recommendations(data.get("dimension_recommendations")),
        "parameter_adjustments": _coerce_parameter_adjustments(data.get("parameter_adjustments")),
        "reason": reasoning or str(data.get("reasoning") or data.get("reason") or ""),
        "notes": {
            "provider_shape": "openrouter_generic",
            "raw": dict(data),
        },
    }
