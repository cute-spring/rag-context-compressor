"""Evaluation metrics and reporting helpers."""

from .metrics import (
    AnswerEvaluationInput,
    EvidenceEvaluationInput,
    RetrievalEvaluationInput,
    compute_answer_metrics,
    compute_evidence_metrics,
    compute_retrieval_metrics,
)
from .report import EvaluationReport, report_to_dict, write_report_json
from .runner import PredictionRecord, build_evaluation_report

__all__ = [
    "AnswerEvaluationInput",
    "EvaluationReport",
    "EvidenceEvaluationInput",
    "PredictionRecord",
    "RetrievalEvaluationInput",
    "build_evaluation_report",
    "compute_answer_metrics",
    "compute_evidence_metrics",
    "compute_retrieval_metrics",
    "report_to_dict",
    "write_report_json",
]
