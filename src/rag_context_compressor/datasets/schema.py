from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any


@dataclass(slots=True)
class PassageRecord:
    passage_id: str
    text: str
    title: str | None = None
    metadata: dict[str, Any] = field(default_factory=dict)


@dataclass(slots=True)
class DocumentRecord:
    doc_id: str
    text: str
    title: str | None = None
    passages: list[PassageRecord] = field(default_factory=list)
    metadata: dict[str, Any] = field(default_factory=dict)


@dataclass(slots=True)
class EvidenceRecord:
    doc_id: str
    text: str
    passage_id: str | None = None
    score: float | None = None
    metadata: dict[str, Any] = field(default_factory=dict)


@dataclass(slots=True)
class QrelRecord:
    doc_id: str
    score: int
    passage_id: str | None = None


@dataclass(slots=True)
class EvaluationSample:
    sample_id: str
    dataset: str
    query: str
    documents: list[DocumentRecord]
    gold_answer: str | None = None
    gold_answers: list[str] = field(default_factory=list)
    gold_evidence: list[EvidenceRecord] = field(default_factory=list)
    qrels: list[QrelRecord] = field(default_factory=list)
    metadata: dict[str, Any] = field(default_factory=dict)

    def answer_aliases(self) -> list[str]:
        aliases = list(self.gold_answers)
        if self.gold_answer and self.gold_answer not in aliases:
            aliases.insert(0, self.gold_answer)
        return aliases
