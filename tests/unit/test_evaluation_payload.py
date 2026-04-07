from rag_context_compressor.core.types import Chunk
from rag_context_compressor.runtime.core_pipeline import CorePipeline
from rag_context_compressor.runtime.evaluation import (
    EvaluationPayloadBuilder,
    EvaluationRecommendation,
    EvaluationTuningRunner,
)


def test_evaluation_payload_includes_raw_and_filtered_views():
    pipeline = CorePipeline()
    chunks = [
        Chunk(
            chunk_id="chunk-1",
            doc_id="doc-1",
            title="Policy",
            text="Employees can apply. Contractors need approval.",
            metadata={"source": "kb"},
        ),
        Chunk(
            chunk_id="chunk-2",
            doc_id="doc-2",
            title="Noise",
            text="Vacation photos and lunch menus.",
            metadata={"source": "noise"},
        ),
    ]

    result = pipeline.run(query="Who can apply?", query_id="sample-006", chunks=chunks)
    payload = EvaluationPayloadBuilder().build(query="Who can apply?", query_id="sample-006", chunks=chunks, answer_window=result)

    assert payload["query_id"] == "sample-006"
    assert payload["raw"]["chunks"][0]["chunk_id"] == "chunk-1"
    assert payload["raw"]["chunks"][1]["chunk_id"] == "chunk-2"
    assert payload["filtered"]["contract_version"] == "answer-window.v2"
    assert payload["filter_audit"]["filter_strategy"] == "threshold_then_neighbor_expand"
    assert payload["filter_audit"]["retained_chunk_ids"] == ["chunk-1"]


def test_evaluation_recommendation_can_request_threshold_adjustment():
    recommendation = EvaluationRecommendation(
        should_adjust=True,
        reason="noise still leaking into the filtered window",
        suggested_relevance_threshold=0.7,
        suggested_window_cap=6,
        suggested_neighbor_window=1,
    )

    assert recommendation.should_adjust is True
    assert recommendation.suggested_relevance_threshold == 0.7
    assert recommendation.suggested_window_cap == 6


def test_evaluation_runner_passes_payload_to_external_evaluator():
    class FakeEvaluator:
        def __init__(self) -> None:
            self.payload = None

        def evaluate(self, payload):
            self.payload = payload
            return EvaluationRecommendation(
                should_adjust=True,
                reason="keep less noise",
                suggested_relevance_threshold=0.75,
                suggested_window_cap=5,
                suggested_neighbor_window=1,
            )

    pipeline = CorePipeline()
    chunks = [
        Chunk(
            chunk_id="chunk-1",
            doc_id="doc-1",
            title="Policy",
            text="Employees can apply. Contractors need approval.",
            metadata={"source": "kb"},
        )
    ]
    result = pipeline.run(query="Who can apply?", query_id="sample-007", chunks=chunks)

    evaluator = FakeEvaluator()
    runner = EvaluationTuningRunner(evaluator=evaluator)
    outcome = runner.run(query="Who can apply?", query_id="sample-007", chunks=chunks, answer_window=result)

    assert evaluator.payload["query_id"] == "sample-007"
    assert evaluator.payload["filter_audit"]["filter_strategy"] == "threshold_then_neighbor_expand"
    assert outcome["recommendation"]["should_adjust"] is True
    assert outcome["recommendation"]["suggested_relevance_threshold"] == 0.75
