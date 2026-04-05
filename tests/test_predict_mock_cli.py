import json

from rag_context_compressor.cli.predict_mock import main


def test_predict_mock_cli_main(tmp_path):
    sample_file = tmp_path / "samples.jsonl"
    output_file = tmp_path / "predictions.jsonl"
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

    exit_code = main(
        [
            "--samples",
            str(sample_file),
            "--output",
            str(output_file),
        ]
    )

    assert exit_code == 0
    payload = json.loads(output_file.read_text(encoding="utf-8").strip())
    assert payload["sample_id"] == "sample-001"
