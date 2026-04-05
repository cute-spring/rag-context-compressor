import json

from rag_context_compressor.datasets import normalize_hotpotqa_to_jsonl


def test_normalize_hotpotqa_to_jsonl(tmp_path):
    input_file = tmp_path / "hotpotqa.json"
    output_file = tmp_path / "normalized.jsonl"
    input_file.write_text(
        (
            '[{'
            '"_id":"sample-hotpot-1",'
            '"question":"Who can apply for reimbursement?",'
            '"answer":"Full-time employees",'
            '"type":"bridge",'
            '"level":"easy",'
            '"supporting_facts":[["Policy"], [0]],'
            '"context":['
            '["Policy",["Full-time employees can apply.","Contractors need HR approval."]]'
            ']'
            '}]'
        ),
        encoding="utf-8",
    )

    normalize_hotpotqa_to_jsonl(input_file, output_file)

    lines = output_file.read_text(encoding="utf-8").strip().splitlines()
    assert len(lines) == 1
    payload = json.loads(lines[0])
    assert payload["dataset"] == "hotpotqa"
    assert payload["gold_answer"] == "Full-time employees"
    assert payload["gold_evidence"][0]["passage_id"].endswith(":p0")
