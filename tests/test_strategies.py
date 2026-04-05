from rag_context_compressor.datasets import DocumentRecord, PassageRecord
from rag_context_compressor.strategies.chunking import SentenceChunker
from rag_context_compressor.strategies.evidence_assembly import EvidenceAssembler
from rag_context_compressor.strategies.reranking import LexicalReranker


def test_sentence_chunker_splits_document_text():
    documents = [
        DocumentRecord(
            doc_id="doc-1",
            title="Policy",
            text="Employees can apply. Contractors need approval.",
        )
    ]

    chunked = SentenceChunker().split_documents(documents)

    assert len(chunked[0].passages) == 2
    assert chunked[0].passages[0].passage_id == "doc-1:p0"


def test_lexical_reranker_ranks_relevant_document_first():
    documents = [
        DocumentRecord(doc_id="doc-1", text="Employees can apply."),
        DocumentRecord(doc_id="doc-2", text="Unrelated budget notes."),
    ]

    ranked = LexicalReranker().rank_documents("Who can apply?", documents)

    assert ranked[0].document.doc_id == "doc-1"
    assert ranked[0].score > ranked[1].score


def test_evidence_assembler_deduplicates_and_filters_low_scores():
    document = DocumentRecord(
        doc_id="doc-1",
        text="Employees can apply.",
        passages=[
            PassageRecord(passage_id="doc-1:p0", text="Employees can apply."),
            PassageRecord(passage_id="doc-1:p1", text="Noise."),
        ],
    )
    reranker = LexicalReranker()
    ranked_passages = reranker.rank_passages("Who can apply?", [document])

    assembled = EvidenceAssembler().assemble(
        ranked_passages,
        [document],
        top_k_passages=2,
        min_score=1.0,
    )

    assert assembled.evidence_ids == ["doc-1:doc-1:p0"]
    assert assembled.answer_text == "Employees can apply."
