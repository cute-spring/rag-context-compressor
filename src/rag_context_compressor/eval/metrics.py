from __future__ import annotations

from dataclasses import dataclass
from typing import Iterable, Sequence


def _normalize_text(value: str) -> str:
    return " ".join(value.strip().lower().split())


def _safe_divide(numerator: float, denominator: float) -> float:
    if denominator == 0:
        return 0.0
    return numerator / denominator


@dataclass(slots=True)
class RetrievalEvaluationInput:
    retrieved_ids: Sequence[str]
    relevant_ids: Sequence[str]


@dataclass(slots=True)
class EvidenceEvaluationInput:
    predicted_ids: Sequence[str]
    gold_ids: Sequence[str]


@dataclass(slots=True)
class AnswerEvaluationInput:
    predicted_answer: str
    gold_answers: Sequence[str]


def compute_retrieval_metrics(
    batches: Iterable[RetrievalEvaluationInput], k_values: Sequence[int] = (5, 10, 20)
) -> dict[str, float]:
    batch_list = list(batches)
    totals: dict[str, float] = {f"recall@{k}": 0.0 for k in k_values}
    totals["mrr@10"] = 0.0

    for batch in batch_list:
        relevant = set(batch.relevant_ids)
        retrieved = list(batch.retrieved_ids)

        for k in k_values:
            top_k = retrieved[:k]
            hit_count = sum(1 for item in top_k if item in relevant)
            totals[f"recall@{k}"] += _safe_divide(hit_count, len(relevant))

        reciprocal_rank = 0.0
        for index, item in enumerate(retrieved[:10], start=1):
            if item in relevant:
                reciprocal_rank = 1.0 / index
                break
        totals["mrr@10"] += reciprocal_rank

    count = len(batch_list)
    if count == 0:
        return {name: 0.0 for name in totals}
    return {name: round(value / count, 6) for name, value in totals.items()}


def compute_evidence_metrics(
    batches: Iterable[EvidenceEvaluationInput],
) -> dict[str, float]:
    batch_list = list(batches)
    precision_total = 0.0
    recall_total = 0.0

    for batch in batch_list:
        predicted = set(batch.predicted_ids)
        gold = set(batch.gold_ids)
        hit_count = len(predicted & gold)
        precision_total += _safe_divide(hit_count, len(predicted))
        recall_total += _safe_divide(hit_count, len(gold))

    count = len(batch_list)
    if count == 0:
        return {"evidence_precision": 0.0, "evidence_recall": 0.0}

    precision = precision_total / count
    recall = recall_total / count
    f1 = _safe_divide(2 * precision * recall, precision + recall)
    return {
        "evidence_precision": round(precision, 6),
        "evidence_recall": round(recall, 6),
        "evidence_f1": round(f1, 6),
    }


def compute_answer_metrics(
    batches: Iterable[AnswerEvaluationInput],
) -> dict[str, float]:
    batch_list = list(batches)
    exact_match_total = 0.0

    for batch in batch_list:
        prediction = _normalize_text(batch.predicted_answer)
        gold_aliases = {_normalize_text(answer) for answer in batch.gold_answers if answer}
        if prediction in gold_aliases:
            exact_match_total += 1.0

    count = len(batch_list)
    if count == 0:
        return {"answer_exact_match": 0.0}
    return {"answer_exact_match": round(exact_match_total / count, 6)}
