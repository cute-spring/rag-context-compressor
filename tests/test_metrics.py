from rag_context_compressor.eval import (
    AnswerEvaluationInput,
    EvidenceEvaluationInput,
    RetrievalEvaluationInput,
    compute_answer_metrics,
    compute_evidence_metrics,
    compute_retrieval_metrics,
)


def test_compute_retrieval_metrics():
    metrics = compute_retrieval_metrics(
        [
            RetrievalEvaluationInput(
                retrieved_ids=["doc-2", "doc-1", "doc-3"],
                relevant_ids=["doc-1", "doc-4"],
            )
        ],
        k_values=(1, 2),
    )

    assert metrics["recall@1"] == 0.0
    assert metrics["recall@2"] == 0.5
    assert metrics["mrr@10"] == 0.5


def test_compute_evidence_metrics():
    metrics = compute_evidence_metrics(
        [
            EvidenceEvaluationInput(
                predicted_ids=["doc-1:p1", "doc-2:p3"],
                gold_ids=["doc-1:p1"],
            )
        ]
    )

    assert metrics["evidence_precision"] == 0.5
    assert metrics["evidence_recall"] == 1.0
    assert round(metrics["evidence_f1"], 6) == 0.666667


def test_compute_answer_metrics():
    metrics = compute_answer_metrics(
        [
            AnswerEvaluationInput(
                predicted_answer="Employees",
                gold_answers=["employees", "staff members"],
            )
        ]
    )

    assert metrics["answer_exact_match"] == 1.0
