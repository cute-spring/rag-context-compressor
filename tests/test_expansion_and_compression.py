from rag_context_compressor.datasets import DocumentRecord, PassageRecord
from rag_context_compressor.strategies.compression import ExtractiveCompressor
from rag_context_compressor.strategies.neighbor_expansion import expand_ranked_passages_with_neighbors
from rag_context_compressor.strategies.reranking import LexicalReranker


def test_neighbor_expansion_includes_adjacent_sentences():
    document = DocumentRecord(
        doc_id="doc-1",
        text="Employees can apply. Contractors need approval. Receipts are required.",
        passages=[
            PassageRecord(passage_id="doc-1:p0", text="Employees can apply.", metadata={"sentence_index": 0}),
            PassageRecord(passage_id="doc-1:p1", text="Contractors need approval.", metadata={"sentence_index": 1}),
            PassageRecord(passage_id="doc-1:p2", text="Receipts are required.", metadata={"sentence_index": 2}),
        ],
    )
    ranked = LexicalReranker().rank_passages("Do contractors need approval?", [document])

    expanded = expand_ranked_passages_with_neighbors(ranked, [document], window=1, top_k_seed_passages=1)

    expanded_ids = [f"{item.doc_id}:{item.passage.passage_id}" for item in expanded]
    assert "doc-1:doc-1:p0" in expanded_ids
    assert "doc-1:doc-1:p1" in expanded_ids
    assert "doc-1:doc-1:p2" in expanded_ids


def test_extractive_compressor_keeps_query_relevant_sentences():
    compressor = ExtractiveCompressor()

    compressed = compressor.compress(
        query="Who can apply for reimbursement?",
        candidate_sentences=[
            "Employees can apply for reimbursement.",
            "This handbook was revised in 2024.",
            "Contractors need approval.",
        ],
        max_sentences=2,
    )

    assert compressed.kept_sentences == ["Employees can apply for reimbursement."]
    assert compressed.compressed_text == "Employees can apply for reimbursement."
