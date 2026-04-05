import json
from pathlib import Path

from rag_context_compressor.datasets import build_regression_subset, load_jsonl_dataset
from rag_context_compressor.eval import PredictionRecord, build_evaluation_report


def test_build_regression_subset(tmp_path):
    input_file = tmp_path / "normalized.jsonl"
    output_file = tmp_path / "regression.jsonl"
    input_file.write_text(
        (
            '{"id":"a","dataset":"demo","query":"Q1","documents":[{"doc_id":"d1","text":"T1","passages":[]}],"gold_answer":"A1","gold_answers":["A1"],"gold_evidence":[],"qrels":[{"doc_id":"d1","score":1}],"metadata":{}}\n'
            '{"id":"b","dataset":"demo","query":"Q2","documents":[{"doc_id":"d2","text":"T2","passages":[]}],"gold_answer":"A2","gold_answers":["A2"],"gold_evidence":[],"qrels":[{"doc_id":"d2","score":1}],"metadata":{}}\n'
        ),
        encoding="utf-8",
    )

    build_regression_subset(input_file, output_file, sample_ids=["b"])

    lines = output_file.read_text(encoding="utf-8").strip().splitlines()
    assert len(lines) == 1
    assert json.loads(lines[0])["id"] == "b"


def test_build_evaluation_report():
    sample_file = Path(__file__).resolve().parents[1] / "eval_data" / "normalized" / "demo-smoke.jsonl"
    samples = load_jsonl_dataset(sample_file)
    predictions = [
        PredictionRecord(
            sample_id="sample-001",
            retrieved_ids=["doc-1"],
            predicted_evidence_ids=["doc-1:doc-1:p1", "doc-1:doc-1:p2"],
            predicted_answer="Full-time employees can apply; contractors need an HR-approved exception.",
        )
    ]

    report = build_evaluation_report(
        run_name="demo-regression",
        dataset_name="demo",
        samples=samples,
        predictions=predictions,
    )

    assert report.sample_count == 1
    assert report.metrics["recall@5"] == 1.0
    assert report.metrics["answer_exact_match"] == 1.0
