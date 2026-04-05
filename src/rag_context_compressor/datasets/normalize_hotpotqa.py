from __future__ import annotations

import json
from pathlib import Path

from .loader import HotpotQALoader


def normalize_hotpotqa_to_jsonl(input_path: str | Path, output_path: str | Path) -> Path:
    """Convert HotpotQA raw JSON into the project's normalized JSONL format."""

    samples = HotpotQALoader().load(input_path)
    destination = Path(output_path)
    destination.parent.mkdir(parents=True, exist_ok=True)

    with destination.open("w", encoding="utf-8") as handle:
        for sample in samples:
            payload = {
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
                        "doc_id": item.doc_id,
                        "passage_id": item.passage_id,
                        "text": item.text,
                        "score": item.score,
                        "metadata": item.metadata,
                    }
                    for item in sample.gold_evidence
                ],
                "qrels": [
                    {
                        "doc_id": item.doc_id,
                        "passage_id": item.passage_id,
                        "score": item.score,
                    }
                    for item in sample.qrels
                ],
                "metadata": sample.metadata,
            }
            handle.write(json.dumps(payload, ensure_ascii=True) + "\n")

    return destination
