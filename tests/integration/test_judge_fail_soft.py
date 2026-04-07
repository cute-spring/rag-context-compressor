from rag_context_compressor.runtime.core_pipeline import CorePipeline
from rag_context_compressor.core.types import Chunk
from rag_context_compressor.judge.protocol import JudgeTimeoutError


class TimeoutJudge:
    def evaluate(self, request):
        raise JudgeTimeoutError("timeout")


def test_core_pipeline_marks_degraded_when_judge_times_out():
    pipeline = CorePipeline(judge=TimeoutJudge())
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

    assert result["window_mode"] == "degraded"
    assert result["trace"]["judge_status"] == "timeout"
    assert result["trace"]["verification_state"] == "degraded"
