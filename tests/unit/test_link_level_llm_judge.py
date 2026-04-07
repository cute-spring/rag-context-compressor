from __future__ import annotations

import json

from rag_context_compressor.cli._shared import window_to_compressed_evidence
from rag_context_compressor.core.types import Chunk
from rag_context_compressor.runtime.core_pipeline import CorePipeline
from rag_context_compressor.runtime.evaluation import (
    LinkLevelEvaluationPayloadBuilder,
    LinkLevelJudgeEvaluationResult,
    LinkLevelJudgeReport,
    LinkLevelJudgeRunner,
    DeepSeekLinkLevelJudgeEvaluator,
    OllamaLinkLevelJudgeEvaluator,
    OpenRouterLinkLevelJudgeEvaluator,
    TwoPassLinkLevelJudgeRunner,
)


def _sample() -> dict[str, object]:
    return {
        "id": "sample-001",
        "query": "Who can apply for the reimbursement?",
        "gold_answer": "Full-time employees can apply; contractors need an HR-approved exception.",
        "gold_answers": ["Full-time employees can apply; contractors need an HR-approved exception."],
        "gold_evidence": [{"doc_id": "doc-1", "passage_id": "p1"}],
    }


def _chunks() -> list[Chunk]:
    return [
        Chunk(
            chunk_id="doc-1",
            doc_id="doc-1",
            title="Reimbursement Policy",
            text="Full-time employees can apply for reimbursement. Contractors are excluded unless HR approves an exception.",
            metadata={"source": "demo-policy"},
        ),
        Chunk(
            chunk_id="doc-2",
            doc_id="doc-2",
            title="Noise",
            text="Vacation photos and lunch menus.",
            metadata={"source": "noise"},
        ),
    ]


def test_link_level_payload_builder_includes_full_chain_artifacts():
    sample = _sample()
    chunks = _chunks()
    window = CorePipeline().run(query=str(sample["query"]), query_id=str(sample["id"]), chunks=chunks)
    compressed = window_to_compressed_evidence(
        sample=sample,
        window=window,
        mode="quality",
        rerank_applied=True,
        rerank_require_healthy=True,
        rerank_health="healthy",
    )

    payload = LinkLevelEvaluationPayloadBuilder().build(
        query=str(sample["query"]),
        query_id=str(sample["id"]),
        chunks=chunks,
        answer_window=window,
        sample=sample,
        baseline_window={"contract_version": "compressed-evidence.v1", "window_text": "noise"},
        compressed_evidence=compressed,
    )

    assert payload["query_id"] == "sample-001"
    assert payload["sample"]["gold_answer"] == sample["gold_answer"]
    assert payload["raw"]["chunks"][0]["chunk_id"] == "doc-1"
    assert payload["pipeline"]["trace"]["filter_audit"]["filter_strategy"] == "threshold_then_neighbor_expand"
    assert payload["pipeline"]["retrieved_doc_scores"]
    assert payload["gold"]["evidence"] == sample["gold_evidence"]
    assert payload["baseline_window"]["contract_version"] == "compressed-evidence.v1"
    assert payload["compressed_evidence"]["contract_version"] == "compressed-evidence.v1"


def test_ollama_link_level_judge_evaluator_parses_structured_json(monkeypatch):
    report_json = {
        "overall_score": 8.5,
        "coverage_score": 9,
        "noise_reduction_score": 8,
        "faithfulness_score": 9,
        "compression_quality_score": 7,
        "keep_critical_info": True,
        "missing_critical_info": [],
        "extra_noise_found": ["lunch menus"],
        "step_by_step_assessment": [{"step": "chunk_rerank", "score": 8, "comment": "reasonable"}],
        "suggestions": ["keep the exception clause"],
        "reason": "good compression with one noisy leftover",
        "notes": {"model": "qwen3.5"},
    }

    class FakeResponse:
        def __init__(self, body: dict[str, object]) -> None:
            self.body = body

        def read(self) -> bytes:
            return json.dumps(self.body).encode("utf-8")

        def __enter__(self) -> "FakeResponse":
            return self

        def __exit__(self, exc_type, exc, tb) -> None:
            return None

    captured = {}

    def fake_urlopen(req, timeout):
        captured["url"] = req.full_url
        captured["timeout"] = timeout
        body = json.loads(req.data.decode("utf-8"))
        captured["model"] = body["model"]
        captured["messages"] = body["messages"]
        captured["format"] = body["format"]
        captured["options"] = body["options"]
        return FakeResponse({"message": {"content": json.dumps(report_json, ensure_ascii=False)}})

    monkeypatch.setattr("rag_context_compressor.runtime.evaluation.request.urlopen", fake_urlopen)

    evaluator = OllamaLinkLevelJudgeEvaluator(base_url="http://127.0.0.1:11434", model="qwen3.5:latest")
    report = evaluator.evaluate({"query_id": "sample-001", "query": "Who can apply?"})

    assert captured["url"] == "http://127.0.0.1:11434/api/chat"
    assert captured["model"] == "qwen3.5:latest"
    assert captured["format"]["type"] == "object"
    assert "overall_score" in captured["format"]["properties"]
    assert captured["options"]["temperature"] == 0
    assert captured["options"]["num_predict"] == 2048
    assert report.overall_score == 8.5
    assert report.keep_critical_info is True
    assert report.extra_noise_found == ["lunch menus"]
    assert report.notes["model"] == "qwen3.5"


def test_ollama_link_level_judge_evaluator_coerces_scalar_fields(monkeypatch):
    class FakeResponse:
        def read(self) -> bytes:
            return json.dumps(
                {
                    "message": {
                        "content": json.dumps(
                            {
                                "overall_score": 7,
                                "coverage_score": 8,
                                "noise_reduction_score": 6,
                                "faithfulness_score": 9,
                                "compression_quality_score": 7,
                                "keep_critical_info": "yes",
                                "missing_critical_info": 0,
                                "extra_noise_found": "noise",
                                "step_by_step_assessment": {"step": "summary", "score": 7},
                                "suggestions": "keep exception clause",
                                "reason": "scalar fields need coercion",
                                "notes": "note",
                            }
                        )
                    }
                }
            ).encode("utf-8")

        def __enter__(self) -> "FakeResponse":
            return self

        def __exit__(self, exc_type, exc, tb) -> None:
            return None

    monkeypatch.setattr(
        "rag_context_compressor.runtime.evaluation.request.urlopen",
        lambda req, timeout: FakeResponse(),
    )

    report = OllamaLinkLevelJudgeEvaluator(base_url="http://127.0.0.1:11434", model="qwen3.5:latest").evaluate(
        {"query_id": "sample-001", "query": "Who can apply?"}
    )

    assert report.keep_critical_info is True
    assert report.missing_critical_info == ["0"]
    assert report.extra_noise_found == ["noise"]
    assert report.step_by_step_assessment == [{"step": "summary", "score": 7}]
    assert report.suggestions == ["keep exception clause"]
    assert report.notes == {"value": "note"}


def test_openrouter_link_level_judge_evaluator_builds_openai_style_request(monkeypatch):
    report_json = {
        "preserves_critical_information": True,
        "removes_noise": True,
        "faithful_to_source": True,
        "overall_score": 1.0,
        "reasoning": "openrouter response",
    }

    captured = {}

    class FakeMessage:
        content = json.dumps(report_json, ensure_ascii=False)
        reasoning_details = [{"text": "model reasoning trace"}]

    class FakeResponse:
        def model_dump(self):
            return {
                "choices": [
                    {
                        "message": {
                            "content": FakeMessage.content,
                            "reasoning_details": FakeMessage.reasoning_details,
                        }
                    }
                ]
            }

    class FakeCompletions:
        def create(self, **kwargs):
            captured["kwargs"] = kwargs
            return FakeResponse()

    class FakeChat:
        completions = FakeCompletions()

    class FakeClient:
        def __init__(self, *, api_key, base_url, timeout):
            captured["client"] = {"api_key": api_key, "base_url": base_url, "timeout": timeout}
            self.chat = FakeChat()

    monkeypatch.setattr("rag_context_compressor.runtime.evaluation.OpenAI", FakeClient)
    monkeypatch.setenv("OPENROUTER_API_KEY", "test-key")

    evaluator = OpenRouterLinkLevelJudgeEvaluator(model="qwen/qwen3.6-plus:free")
    report = evaluator.evaluate({"query_id": "sample-001", "query": "Who can apply?"})

    assert captured["client"] == {
        "api_key": "test-key",
        "base_url": "https://openrouter.ai/api/v1",
        "timeout": 120.0,
    }
    assert captured["kwargs"]["model"] == "qwen/qwen3.6-plus:free"
    assert captured["kwargs"]["extra_body"]["reasoning"]["enabled"] is True
    assert captured["kwargs"]["response_format"]["type"] == "json_object"
    assert captured["kwargs"]["max_tokens"] == 768
    assert report.overall_score == 10.0
    assert report.coverage_score == 10.0
    assert report.keep_critical_info is True
    assert report.reason == "model reasoning trace"
    assert report.notes["provider_shape"] == "openrouter_simplified"


def test_deepseek_link_level_judge_evaluator_uses_deepseek_api(monkeypatch):
    report_json = {
        "overall_score": 8.0,
        "coverage_score": 8.0,
        "noise_reduction_score": 8.0,
        "faithfulness_score": 9.0,
        "compression_quality_score": 8.5,
        "keep_critical_info": True,
        "missing_critical_info": [],
        "extra_noise_found": [],
        "step_by_step_assessment": [],
        "suggestions": [],
        "reason": "deepseek response",
        "notes": {},
    }

    captured = {}

    class FakeResponse:
        def model_dump(self):
            return {
                "choices": [
                    {
                        "message": {
                            "content": json.dumps(report_json, ensure_ascii=False),
                            "reasoning_details": [{"text": "deepseek reasoning"}],
                        }
                    }
                ]
            }

    class FakeCompletions:
        def create(self, **kwargs):
            captured["kwargs"] = kwargs
            return FakeResponse()

    class FakeChat:
        completions = FakeCompletions()

    class FakeClient:
        def __init__(self, *, api_key, base_url, timeout):
            captured["client"] = {"api_key": api_key, "base_url": base_url, "timeout": timeout}
            self.chat = FakeChat()

    monkeypatch.setattr("rag_context_compressor.runtime.evaluation.OpenAI", FakeClient)
    monkeypatch.setenv("DEEPSEEK_API_KEY", "deepseek-test-key")

    evaluation = DeepSeekLinkLevelJudgeEvaluator(model="deepseek-chat").evaluate_with_metadata(
        {"query_id": "sample-001"}
    )

    assert captured["client"] == {
        "api_key": "deepseek-test-key",
        "base_url": "https://api.deepseek.com",
        "timeout": 120.0,
    }
    assert captured["kwargs"]["model"] == "deepseek-chat"
    assert evaluation.report.overall_score == 8.0
    assert evaluation.report.reason == "deepseek response"
    assert evaluation.reasoning == "deepseek reasoning"


def test_two_pass_link_level_judge_runner_keeps_both_passes():
    sample = _sample()
    chunks = _chunks()
    window = CorePipeline().run(query=str(sample["query"]), query_id=str(sample["id"]), chunks=chunks)

    class FakePrimaryEvaluator:
        def evaluate_with_metadata(self, payload):
            self.payload = payload
            return LinkLevelJudgeEvaluationResult(
                report=LinkLevelJudgeReport(
                    overall_score=8.0,
                    coverage_score=8.5,
                    noise_reduction_score=8.0,
                    faithfulness_score=8.5,
                    compression_quality_score=8.0,
                    keep_critical_info=True,
                    missing_critical_info=[],
                    extra_noise_found=[],
                    step_by_step_assessment=[{"step": "coverage", "score": 8.5}],
                    suggestions=["keep exception clause"],
                    reason="primary pass",
                    notes={"stage": "initial"},
                ),
                provider="openrouter",
                model="qwen/qwen3.6-plus:free",
                reasoning="initial reasoning",
                reasoning_details=[{"text": "trace"}],
                raw_response={"choices": []},
                normalized_payload={"overall_score": 8.0},
            )

    class FakeCriticEvaluator:
        def evaluate_with_metadata(self, payload):
            self.payload = payload
            return LinkLevelJudgeEvaluationResult(
                report=LinkLevelJudgeReport(
                    overall_score=9.0,
                    coverage_score=9.0,
                    noise_reduction_score=9.0,
                    faithfulness_score=9.5,
                    compression_quality_score=9.0,
                    keep_critical_info=True,
                    missing_critical_info=[],
                    extra_noise_found=[],
                    step_by_step_assessment=[{"step": "critic", "score": 9.0}],
                    suggestions=["final pass"],
                    is_good_enough=True,
                    needs_adjustment=False,
                    decision="keep",
                    adjustment_summary="overall output is already good enough",
                    dimension_recommendations=[
                        {
                            "dimension": "coverage",
                            "status": "ok",
                            "issue": "",
                            "suggested_adjustment": "keep current threshold",
                            "target_parameters": [],
                            "expected_effect": "no change needed",
                            "priority": "low",
                            "confidence": 0.95,
                        }
                    ],
                    parameter_adjustments=[
                        {
                            "parameter": "relevance_threshold",
                            "direction": "keep",
                            "suggestion": "no change",
                            "rationale": "coverage is already sufficient",
                            "expected_effect": "stable output",
                            "priority": "low",
                            "confidence": 0.95,
                        }
                    ],
                    reason="critic pass",
                    notes={"stage": "critic"},
                ),
                provider="deepseek",
                model="deepseek-chat",
                reasoning="critic reasoning",
                reasoning_details=[{"text": "critic trace"}],
                raw_response={"choices": []},
                normalized_payload={"overall_score": 9.0},
            )

    primary = FakePrimaryEvaluator()
    critic = FakeCriticEvaluator()
    runner = TwoPassLinkLevelJudgeRunner(primary_evaluator=primary, critic_evaluator=critic)
    result = runner.run(
        query=str(sample["query"]),
        query_id=str(sample["id"]),
        chunks=chunks,
        answer_window=window,
        sample=sample,
    )

    assert result["report"]["overall_score"] == 9.0
    assert result["passes"]["initial"]["provider"] == "openrouter"
    assert result["passes"]["critic"]["provider"] == "deepseek"
    assert critic.payload["prior_judge"]["report"]["overall_score"] == 8.0
    assert result["passes"]["critic"]["report"]["is_good_enough"] is True
    assert result["passes"]["critic"]["report"]["decision"] == "keep"
    assert result["passes"]["critic"]["report"]["dimension_recommendations"][0]["dimension"] == "coverage"


def test_link_level_judge_runner_serializes_report():
    class FakeEvaluator:
        def __init__(self) -> None:
            self.payload = None

        def evaluate(self, payload):
            self.payload = payload
            return LinkLevelJudgeReport(
                overall_score=9.0,
                coverage_score=9.5,
                noise_reduction_score=8.5,
                faithfulness_score=9.0,
                compression_quality_score=8.0,
                keep_critical_info=True,
                missing_critical_info=[],
                extra_noise_found=[],
                step_by_step_assessment=[{"step": "passage_rerank", "score": 9}],
                suggestions=["keep current threshold"],
                reason="payload looks strong",
                notes={"source": "fake"},
            )

    sample = _sample()
    chunks = _chunks()
    window = CorePipeline().run(query=str(sample["query"]), query_id=str(sample["id"]), chunks=chunks)

    runner = LinkLevelJudgeRunner(evaluator=FakeEvaluator())
    result = runner.run(
        query=str(sample["query"]),
        query_id=str(sample["id"]),
        chunks=chunks,
        answer_window=window,
        sample=sample,
    )

    assert result["payload"]["query_id"] == "sample-001"
    assert result["report"]["overall_score"] == 9.0
    assert result["report"]["notes"] == {"source": "fake"}
