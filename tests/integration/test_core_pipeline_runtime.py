from rag_context_compressor.runtime.core_pipeline import CorePipeline
from rag_context_compressor.core.types import Chunk


def test_core_pipeline_returns_answer_window_v2_payload():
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

    result = pipeline.run(query="Who can apply?", query_id="sample-001", chunks=chunks)

    assert result["contract_version"] == "answer-window.v2"
    assert result["query_id"] == "sample-001"
    assert result["items"]
    assert "trace" in result


def test_core_pipeline_filters_low_relevance_chunks_from_window():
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
            title="Irrelevant",
            text="Vacation photos and lunch menus.",
            metadata={"source": "noise"},
        ),
    ]

    result = pipeline.run(query="Who can apply?", query_id="sample-002", chunks=chunks)

    assert len(result["items"]) == 2
    assert all(item["doc_id"] == "doc-1" for item in result["items"])


def test_core_pipeline_falls_back_to_best_chunk_when_all_inputs_are_noise():
    pipeline = CorePipeline()
    chunks = [
        Chunk(
            chunk_id="chunk-1",
            doc_id="doc-1",
            title="Noise",
            text="Vacation photos and lunch menus.",
            metadata={"source": "noise"},
        ),
        Chunk(
            chunk_id="chunk-2",
            doc_id="doc-2",
            title="Also Noise",
            text="Weekend plans and weather updates.",
            metadata={"source": "noise"},
        ),
    ]

    result = pipeline.run(query="Who can apply?", query_id="sample-003", chunks=chunks)

    assert len(result["items"]) == 1
    assert result["trace"]["selection_fallback"] is True


def test_core_pipeline_preserves_user_metadata_on_answer_items():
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

    result = pipeline.run(
        query="Who can apply?",
        query_id="sample-004",
        chunks=chunks,
        user_metadata={"tenant": "acme"},
    )

    assert result["items"][0]["user_metadata"] == {"tenant": "acme"}


def test_core_pipeline_records_filter_audit_for_llm_evaluation():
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

    result = pipeline.run(query="Who can apply?", query_id="sample-005", chunks=chunks)

    audit = result["trace"]["filter_audit"]
    assert audit["raw_chunk_ids"] == ["chunk-1", "chunk-2"]
    assert audit["retained_chunk_ids"] == ["chunk-1"]
    assert audit["filtered_chunk_ids"] == ["chunk-2"]
    assert audit["retained_passage_ids"] == ["chunk-1:p0", "chunk-1:p1"]
    assert audit["filter_strategy"] == "threshold_then_neighbor_expand"
