from rag_context_compressor.core.rerank import ChunkRanker, PassageRanker
from rag_context_compressor.core.types import Chunk, Passage


def test_chunk_ranker_returns_normalized_scores_in_descending_order():
    ranker = ChunkRanker()
    chunks = [
        Chunk(chunk_id="chunk-1", doc_id="doc-1", title="Policy", text="Employees can apply.", metadata={}),
        Chunk(chunk_id="chunk-2", doc_id="doc-2", title="Noise", text="Vacation photos and lunch menus.", metadata={}),
    ]

    ranked = ranker.rank(query="Who can apply?", chunks=chunks, intent="INTENT_INFORMATION")

    assert ranked[0].chunk.chunk_id == "chunk-1"
    assert 0.0 < ranked[0].score <= 1.0
    assert ranked[1].score == 0.0


def test_passage_ranker_prefers_more_query_overlap():
    ranker = PassageRanker()
    passages = [
        Passage("p0", "chunk-1", "doc-1", "Employees can apply.", "Policy", 0, {}),
        Passage("p1", "chunk-1", "doc-1", "General notes only.", "Policy", 1, {}),
    ]

    ranked = ranker.rank(query="Who can apply?", passages=passages, intent="INTENT_INFORMATION")

    assert ranked[0].passage.passage_id == "p0"
    assert ranked[0].score >= ranked[1].score
