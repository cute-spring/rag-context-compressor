from __future__ import annotations

import json
from abc import ABC, abstractmethod
from pathlib import Path
from typing import Any

from .schema import (
    DocumentRecord,
    EvaluationSample,
    EvidenceRecord,
    PassageRecord,
    QrelRecord,
)


class DatasetLoader(ABC):
    """Converts external datasets into the project's normalized evaluation schema."""

    @abstractmethod
    def load(self, path: str | Path) -> list[EvaluationSample]:
        raise NotImplementedError


class JsonlDatasetLoader(DatasetLoader):
    """Loads normalized JSONL files that already match the internal schema."""

    def load(self, path: str | Path) -> list[EvaluationSample]:
        dataset_path = Path(path)
        samples: list[EvaluationSample] = []
        with dataset_path.open("r", encoding="utf-8") as handle:
            for line_number, line in enumerate(handle, start=1):
                if not line.strip():
                    continue
                payload = json.loads(line)
                try:
                    samples.append(_sample_from_dict(payload))
                except KeyError as exc:
                    raise ValueError(
                        f"Missing required field {exc!s} in {dataset_path} line {line_number}"
                    ) from exc
        return samples


def load_jsonl_dataset(path: str | Path) -> list[EvaluationSample]:
    return JsonlDatasetLoader().load(path)


class HotpotQALoader(DatasetLoader):
    """Loads HotpotQA-style JSON into the internal normalized schema."""

    def load(self, path: str | Path) -> list[EvaluationSample]:
        dataset_path = Path(path)
        payload = json.loads(dataset_path.read_text(encoding="utf-8"))
        if not isinstance(payload, list):
            raise ValueError("HotpotQA loader expects a JSON array at the top level")

        return [sample_from_hotpotqa_payload(item) for item in payload]


class FinanceBenchLoader(DatasetLoader):
    """Loads FinanceBench JSONL or JSON arrays into the internal normalized schema."""

    def load(self, path: str | Path) -> list[EvaluationSample]:
        dataset_path = Path(path)
        if dataset_path.suffix == ".jsonl":
            records = [
                json.loads(line)
                for line in dataset_path.read_text(encoding="utf-8").splitlines()
                if line.strip()
            ]
        else:
            payload = json.loads(dataset_path.read_text(encoding="utf-8"))
            if not isinstance(payload, list):
                raise ValueError("FinanceBench loader expects a JSON array or JSONL records")
            records = payload

        return [sample_from_financebench_payload(item) for item in records]


def sample_from_boolq_payload(payload: dict[str, Any]) -> EvaluationSample:
    doc_id = f"boolq-doc-{payload.get('idx', '0')}"
    passage_id = f"{doc_id}:p0"
    passage_text = payload["passage"]
    answer = "yes" if bool(payload.get("label")) else "no"
    documents = [
        DocumentRecord(
            doc_id=doc_id,
            title="BoolQ passage",
            text=passage_text,
            passages=[
                PassageRecord(
                    passage_id=passage_id,
                    text=passage_text,
                    title="BoolQ passage",
                    metadata={},
                )
            ],
            metadata={},
        )
    ]
    return EvaluationSample(
        sample_id=f"boolq-{payload.get('idx', '0')}",
        dataset="boolq",
        query=payload["question"],
        documents=documents,
        gold_answer=answer,
        gold_answers=[answer],
        gold_evidence=[
            EvidenceRecord(
                doc_id=doc_id,
                passage_id=passage_id,
                text=passage_text,
                metadata={},
            )
        ],
        qrels=[QrelRecord(doc_id=doc_id, score=1)],
        metadata={},
    )


def _sample_from_dict(payload: dict[str, Any]) -> EvaluationSample:
    documents = [
        DocumentRecord(
            doc_id=document["doc_id"],
            title=document.get("title"),
            text=document["text"],
            passages=[
                PassageRecord(
                    passage_id=passage["passage_id"],
                    text=passage["text"],
                    title=passage.get("title"),
                    metadata=passage.get("metadata", {}),
                )
                for passage in document.get("passages", [])
            ],
            metadata=document.get("metadata", {}),
        )
        for document in payload["documents"]
    ]

    evidence = [
        EvidenceRecord(
            doc_id=item["doc_id"],
            passage_id=item.get("passage_id"),
            text=item["text"],
            score=item.get("score"),
            metadata=item.get("metadata", {}),
        )
        for item in payload.get("gold_evidence", [])
    ]

    qrels = [
        QrelRecord(
            doc_id=item["doc_id"],
            score=item["score"],
            passage_id=item.get("passage_id"),
        )
        for item in payload.get("qrels", [])
    ]

    return EvaluationSample(
        sample_id=payload["id"],
        dataset=payload["dataset"],
        query=payload["query"],
        documents=documents,
        gold_answer=payload.get("gold_answer"),
        gold_answers=payload.get("gold_answers", []),
        gold_evidence=evidence,
        qrels=qrels,
        metadata=payload.get("metadata", {}),
    )


def sample_from_hotpotqa_payload(payload: dict[str, Any]) -> EvaluationSample:
    context_items = payload.get("context", [])
    supporting_facts = payload.get("supporting_facts", {})
    if isinstance(supporting_facts, dict):
        supporting_titles = supporting_facts.get("title", [])
        supporting_sentence_indices = supporting_facts.get("sent_id", [])
    else:
        supporting_titles = supporting_facts[0] if isinstance(supporting_facts, list) and len(supporting_facts) > 0 else []
        supporting_sentence_indices = (
            supporting_facts[1] if isinstance(supporting_facts, list) and len(supporting_facts) > 1 else []
        )

    support_pairs = list(zip(supporting_titles, supporting_sentence_indices))
    support_map: dict[str, set[int]] = {}
    for title, sentence_index in support_pairs:
        support_map.setdefault(title, set()).add(int(sentence_index))

    documents: list[DocumentRecord] = []
    gold_evidence: list[EvidenceRecord] = []
    qrels: list[QrelRecord] = []

    if isinstance(context_items, dict):
        raw_titles = context_items.get("title", [])
        raw_sentences = context_items.get("sentences", [])
        normalized_context_items = list(zip(raw_titles, raw_sentences))
    else:
        normalized_context_items = context_items

    for doc_index, item in enumerate(normalized_context_items):
        title = item[0]
        sentences = item[1]
        doc_id = f"hotpotqa-doc-{doc_index}"
        passages: list[PassageRecord] = []
        full_text_parts: list[str] = []

        for sentence_index, sentence in enumerate(sentences):
            passage_id = f"{doc_id}:p{sentence_index}"
            passages.append(
                PassageRecord(
                    passage_id=passage_id,
                    title=title,
                    text=sentence,
                    metadata={"sentence_index": sentence_index},
                )
            )
            full_text_parts.append(sentence)

            if sentence_index in support_map.get(title, set()):
                gold_evidence.append(
                    EvidenceRecord(
                        doc_id=doc_id,
                        passage_id=passage_id,
                        text=sentence,
                        metadata={
                            "title": title,
                            "sentence_index": sentence_index,
                        },
                    )
                )

        if title in support_map:
            qrels.append(QrelRecord(doc_id=doc_id, score=1))

        documents.append(
            DocumentRecord(
                doc_id=doc_id,
                title=title,
                text=" ".join(full_text_parts),
                passages=passages,
                metadata={"title": title},
            )
        )

    return EvaluationSample(
        sample_id=str(payload.get("_id") or payload.get("id")),
        dataset="hotpotqa",
        query=payload["question"],
        documents=documents,
        gold_answer=payload.get("answer"),
        gold_answers=[payload["answer"]] if payload.get("answer") else [],
        gold_evidence=gold_evidence,
        qrels=qrels,
        metadata={
            "type": payload.get("type"),
            "level": payload.get("level"),
        },
    )


def sample_from_financebench_payload(payload: dict[str, Any]) -> EvaluationSample:
    doc_name = payload.get("doc_name") or "financebench-document"
    doc_id = str(doc_name)
    evidence_items = payload.get("evidence", [])
    passages: list[PassageRecord] = []
    gold_evidence: list[EvidenceRecord] = []

    for index, item in enumerate(evidence_items):
        evidence_text = item.get("evidence_text", "")
        passage_id = f"{doc_id}:p{index}"
        metadata = {
            key: value for key, value in item.items() if key != "evidence_text"
        }
        passages.append(
            PassageRecord(
                passage_id=passage_id,
                title=doc_name,
                text=evidence_text,
                metadata=metadata,
            )
        )
        gold_evidence.append(
            EvidenceRecord(
                doc_id=doc_id,
                passage_id=passage_id,
                text=evidence_text,
                metadata=metadata,
            )
        )

    document_text = "\n\n".join(
        passage.text for passage in passages if passage.text.strip()
    ) or payload.get("justification", "")

    documents = [
        DocumentRecord(
            doc_id=doc_id,
            title=doc_name,
            text=document_text,
            passages=passages,
            metadata={
                "company": payload.get("company"),
                "doc_link": payload.get("doc_link"),
                "doc_type": payload.get("doc_type"),
                "doc_period": payload.get("doc_period"),
            },
        )
    ]

    qrels = [QrelRecord(doc_id=doc_id, score=1)] if gold_evidence else []
    gold_answers = [payload["answer"]] if payload.get("answer") else []

    return EvaluationSample(
        sample_id=str(payload["financebench_id"]),
        dataset="financebench",
        query=payload["question"],
        documents=documents,
        gold_answer=payload.get("answer"),
        gold_answers=gold_answers,
        gold_evidence=gold_evidence,
        qrels=qrels,
        metadata={
            "company": payload.get("company"),
            "question_type": payload.get("question_type"),
            "question_reasoning": payload.get("question_reasoning"),
            "dataset_subset_label": payload.get("dataset_subset_label"),
            "justification": payload.get("justification"),
            "gics_sector": payload.get("gics_sector"),
        },
    )
