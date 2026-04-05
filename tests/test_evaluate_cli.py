import json

from rag_context_compressor.cli.evaluate import load_predictions, main


def test_load_predictions(tmp_path):
    prediction_file = tmp_path / "predictions.jsonl"
    prediction_file.write_text(
        (
            '{"sample_id":"sample-001","retrieved_ids":["doc-1"],'
            '"predicted_evidence_ids":["doc-1:doc-1:p1"],'
            '"predicted_answer":"Employees can apply."}\n'
        ),
        encoding="utf-8",
    )

    predictions = load_predictions(prediction_file)

    assert len(predictions) == 1
    assert predictions[0].sample_id == "sample-001"


def test_evaluate_cli_main(tmp_path):
    sample_file = tmp_path / "samples.jsonl"
    sample_file.write_text(
        (
            '{"id":"sample-001","dataset":"demo","query":"Who can apply?",'
            '"documents":[{"doc_id":"doc-1","text":"Employees can apply.","passages":[{"passage_id":"doc-1:p1","text":"Employees can apply."}]}],'
            '"gold_answer":"Employees can apply.","gold_answers":["Employees can apply."],'
            '"gold_evidence":[{"doc_id":"doc-1","passage_id":"doc-1:p1","text":"Employees can apply."}],'
            '"qrels":[{"doc_id":"doc-1","score":1}],"metadata":{}}\n'
        ),
        encoding="utf-8",
    )
    prediction_file = tmp_path / "predictions.jsonl"
    prediction_file.write_text(
        (
            '{"sample_id":"sample-001","retrieved_ids":["doc-1"],'
            '"predicted_evidence_ids":["doc-1:doc-1:p1"],'
            '"predicted_answer":"Employees can apply."}\n'
        ),
        encoding="utf-8",
    )
    report_file = tmp_path / "report.json"

    exit_code = main(
        [
            "--samples",
            str(sample_file),
            "--predictions",
            str(prediction_file),
            "--output",
            str(report_file),
            "--run-name",
            "smoke-cli",
            "--dataset-name",
            "demo",
        ]
    )

    assert exit_code == 0
    payload = json.loads(report_file.read_text(encoding="utf-8"))
    assert payload["run_name"] == "smoke-cli"
    assert payload["metrics"]["answer_exact_match"] == 1.0
