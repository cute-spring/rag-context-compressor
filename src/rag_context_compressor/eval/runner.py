from __future__ import annotations

from dataclasses import dataclass
from typing import Iterable, Sequence

from rag_context_compressor.datasets import EvaluationSample

from .metrics import (
    AnswerEvaluationInput,
    EvidenceEvaluationInput,
    RetrievalEvaluationInput,
    compute_answer_metrics,
    compute_evidence_metrics,
    compute_retrieval_metrics,
)
from .report import EvaluationReport


@dataclass(slots=True)
class PredictionRecord:
    sample_id: str
    retrieved_ids: Sequence[str]
    predicted_evidence_ids: Sequence[str]
    predicted_answer: str


def build_evaluation_report(
    *,
    run_name: str,
    dataset_name: str,
    samples: Iterable[EvaluationSample],
    predictions: Iterable[PredictionRecord],
    notes: list[str] | None = None,
) -> EvaluationReport:
    sample_map = {sample.sample_id: sample for sample in samples}
    prediction_list = list(predictions)

    retrieval_inputs: list[RetrievalEvaluationInput] = []
    evidence_inputs: list[EvidenceEvaluationInput] = []
    answer_inputs: list[AnswerEvaluationInput] = []

    for prediction in prediction_list:
        sample = sample_map[prediction.sample_id]
        relevant_ids = [qrel.doc_id for qrel in sample.qrels]
        gold_evidence_ids = [
            _evidence_identifier(item.doc_id, item.passage_id) for item in sample.gold_evidence
        ]

        retrieval_inputs.append(
            RetrievalEvaluationInput(
                retrieved_ids=list(prediction.retrieved_ids),
                relevant_ids=relevant_ids,
            )
        )
        evidence_inputs.append(
            EvidenceEvaluationInput(
                predicted_ids=list(prediction.predicted_evidence_ids),
                gold_ids=gold_evidence_ids,
            )
        )
        answer_inputs.append(
            AnswerEvaluationInput(
                predicted_answer=prediction.predicted_answer,
                gold_answers=sample.answer_aliases(),
            )
        )

    metrics: dict[str, float] = {}
    metrics.update(compute_retrieval_metrics(retrieval_inputs))
    metrics.update(compute_evidence_metrics(evidence_inputs))
    metrics.update(compute_answer_metrics(answer_inputs))

    return EvaluationReport(
        run_name=run_name,
        dataset_name=dataset_name,
        metrics=metrics,
        sample_count=len(prediction_list),
        notes=notes or [],
    )


def _evidence_identifier(doc_id: str, passage_id: str | None) -> str:
    if passage_id:
        return f"{doc_id}:{passage_id}"
    return doc_id
