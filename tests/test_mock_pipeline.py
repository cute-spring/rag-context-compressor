import json

from rag_context_compressor.pipeline.mock import run_mock_pipeline_from_jsonl


def test_run_mock_pipeline_from_jsonl(tmp_path):
    sample_file = tmp_path / "samples.jsonl"
    output_file = tmp_path / "predictions.jsonl"
    sample_file.write_text(
        (
            '{"id":"sample-001","dataset":"demo","query":"Who can apply?",'
            '"documents":[{"doc_id":"doc-1","text":"Employees can apply.","passages":[{"passage_id":"doc-1:p1","text":"Employees can apply."}]},'
            '{"doc_id":"doc-2","text":"Unrelated text.","passages":[{"passage_id":"doc-2:p1","text":"Unrelated text."}]}],'
            '"gold_answer":"Employees can apply.","gold_answers":["Employees can apply."],'
            '"gold_evidence":[{"doc_id":"doc-1","passage_id":"doc-1:p1","text":"Employees can apply."}],'
            '"qrels":[{"doc_id":"doc-1","score":1}],"metadata":{}}\n'
        ),
        encoding="utf-8",
    )

    run_mock_pipeline_from_jsonl(sample_file, output_file)

    lines = output_file.read_text(encoding="utf-8").strip().splitlines()
    assert len(lines) == 1
    payload = json.loads(lines[0])
    assert payload["sample_id"] == "sample-001"
    assert payload["retrieved_ids"][0] == "doc-1"
    assert payload["predicted_answer"] == "Employees"

