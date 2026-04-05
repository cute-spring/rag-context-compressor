import json

from rag_context_compressor.datasets import build_public_eval_sets, load_jsonl_dataset


class _FakeDatasetsModule:
    def load_dataset(self, name, config=None, split=None, **kwargs):
        if name == "hotpotqa/hotpot_qa":
            return [
                {
                    "_id": "hp-1",
                    "question": "Who can apply for reimbursement?",
                    "answer": "Full-time employees",
                    "type": "bridge",
                    "level": "easy",
                    "supporting_facts": [["Policy"], [0]],
                    "context": [["Policy", ["Full-time employees can apply.", "Contractors need HR approval."]]],
                },
                {
                    "_id": "hp-2",
                    "question": "Who approves contractor reimbursement?",
                    "answer": "HR",
                    "type": "comparison",
                    "level": "medium",
                    "supporting_facts": [["Policy"], [1]],
                    "context": [["Policy", ["Full-time employees can apply.", "Contractors need HR approval."]]],
                },
            ]
        if name == "PatronusAI/financebench":
            return [
                {
                    "financebench_id": "fb-1",
                    "company": "3M",
                    "doc_name": "3M_2018_10K",
                    "question_type": "metrics-generated",
                    "question_reasoning": "Information extraction",
                    "question": "What is the FY2018 capital expenditure amount for 3M?",
                    "answer": "$1577.00",
                    "justification": "Extract from 10-K.",
                    "dataset_subset_label": "OPEN_SOURCE",
                    "evidence": [
                        {
                            "evidence_text": "Purchases of property, plant and equipment (PP&E): $1,577",
                            "evidence_page_num": 59,
                        }
                    ],
                    "doc_type": "10k",
                    "doc_period": 2018,
                    "doc_link": "https://example.com/3m.pdf",
                }
            ]
        if name == "super_glue":
            return [
                {
                    "question": "is the sky blue",
                    "passage": "The sky often appears blue because shorter wavelengths scatter more strongly.",
                    "idx": 1,
                    "label": 1,
                }
            ]
        raise AssertionError(f"Unexpected dataset request: {name} {config} {split}")


def test_build_public_eval_sets(monkeypatch, tmp_path):
    monkeypatch.setattr(
        "rag_context_compressor.datasets.public_eval_builder._import_hf_datasets",
        lambda: _FakeDatasetsModule(),
    )
    monkeypatch.setattr(
        "rag_context_compressor.datasets.public_eval_builder._fetch_source_revisions",
        lambda repos: {key: f"{key}-sha" for key in repos},
    )

    summary = build_public_eval_sets(
        tmp_path,
        hotpotqa_limit=2,
        financebench_limit=1,
        boolq_limit=1,
        regression_per_dataset=1,
    )

    assert summary.hotpotqa_count == 2
    assert summary.financebench_count == 1
    assert summary.boolq_count == 1
    assert summary.scanned_hotpotqa_count == 2
    assert summary.scanned_financebench_count == 1
    assert summary.scanned_boolq_count == 1
    assert summary.mixed_benchmark_count == 4

    mixed_benchmark = load_jsonl_dataset(tmp_path / "curated" / "benchmark" / "mixed-benchmark-4.jsonl")
    assert len(mixed_benchmark) == 4

    manifest = json.loads((tmp_path / "curated" / "benchmark" / "manifest.json").read_text(encoding="utf-8"))
    assert manifest["mixed_regression_count"] == 3
    assert manifest["sources"]["boolq"]["revision"] == "boolq-sha"
