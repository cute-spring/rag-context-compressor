from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from .schema import EvaluationSample


def sample_to_dict(sample: EvaluationSample) -> dict[str, Any]:
    return {
        "id": sample.sample_id,
        "dataset": sample.dataset,
        "query": sample.query,
        "documents": [
            {
                "doc_id": document.doc_id,
                "title": document.title,
                "text": document.text,
                "passages": [
                    {
                        "passage_id": passage.passage_id,
                        "text": passage.text,
                        "title": passage.title,
                        "metadata": passage.metadata,
                    }
                    for passage in document.passages
                ],
                "metadata": document.metadata,
            }
            for document in sample.documents
        ],
        "gold_answer": sample.gold_answer,
        "gold_answers": sample.gold_answers,
        "gold_evidence": [
            {
                "doc_id": evidence.doc_id,
                "passage_id": evidence.passage_id,
                "text": evidence.text,
                "score": evidence.score,
                "metadata": evidence.metadata,
            }
            for evidence in sample.gold_evidence
        ],
        "qrels": [
            {
                "doc_id": qrel.doc_id,
                "passage_id": qrel.passage_id,
                "score": qrel.score,
            }
            for qrel in sample.qrels
        ],
        "metadata": sample.metadata,
    }


def write_samples_jsonl(samples: list[EvaluationSample], path: str | Path) -> Path:
    output_path = Path(path)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    with output_path.open("w", encoding="utf-8") as handle:
        for sample in samples:
            handle.write(json.dumps(sample_to_dict(sample), ensure_ascii=False))
            handle.write("\n")
    return output_path
