from rag_context_compressor.runtime.core_pipeline import CorePipeline, CorePipelineConfig
from rag_context_compressor.core.types import Chunk, EnhancementDecision


class CustomEnhancementStrategy:
    def decide(self, *, query, intent, chunks, passages, window, trace):
        return EnhancementDecision(
            should_enhance=True,
            reason="custom strategy",
            action="upgrade",
        )


def test_pipeline_uses_callback_strategy_when_enabled():
    pipeline = CorePipeline(
        config=CorePipelineConfig(
            enable_enhancement_callback=True,
            enhancement_strategy=CustomEnhancementStrategy(),
        )
    )
    chunks = [
        Chunk(
            chunk_id="chunk-1",
            doc_id="doc-1",
            title="Policy",
            text="Employees can apply.",
            metadata={},
        )
    ]

    result = pipeline.run(query="Who can apply?", query_id="q1", chunks=chunks)

    assert result["trace"]["enhancement_decision"]["should_enhance"] is True
    assert result["trace"]["enhancement_decision"]["reason"] == "custom strategy"
