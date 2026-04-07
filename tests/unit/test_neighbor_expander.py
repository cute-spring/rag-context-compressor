from rag_context_compressor.core.expand import NeighborExpander
from rag_context_compressor.core.types import Passage


def test_neighbor_expander_keeps_adjacent_passages():
    expander = NeighborExpander()
    passages = [
        Passage("p0", "chunk-1", "doc-1", "A", "Title", 0, {}),
        Passage("p1", "chunk-1", "doc-1", "B", "Title", 1, {}),
        Passage("p2", "chunk-1", "doc-1", "C", "Title", 2, {}),
    ]

    expanded = expander.expand(seed_passages=[passages[1]], all_passages=passages, window=1)

    assert [item.passage_id for item in expanded] == ["p0", "p1", "p2"]
