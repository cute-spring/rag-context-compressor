from rag_context_compressor.datasets import load_jsonl_dataset


def test_load_jsonl_dataset(tmp_path):
    dataset_file = tmp_path / "samples.jsonl"
    dataset_file.write_text(
        (
            '{"id":"sample-1","dataset":"demo","query":"Who can apply?",'
            '"documents":[{"doc_id":"doc-1","title":"Policy","text":"Employees can apply.",'
            '"passages":[{"passage_id":"p1","text":"Employees can apply."}]}],'
            '"gold_answer":"Employees","gold_answers":["Employees"],'
            '"gold_evidence":[{"doc_id":"doc-1","passage_id":"p1","text":"Employees can apply."}],'
            '"qrels":[{"doc_id":"doc-1","score":1}],"metadata":{"task_type":"policy_qa"}}\n'
        ),
        encoding="utf-8",
    )

    samples = load_jsonl_dataset(dataset_file)

    assert len(samples) == 1
    sample = samples[0]
    assert sample.sample_id == "sample-1"
    assert sample.documents[0].passages[0].passage_id == "p1"
    assert sample.answer_aliases() == ["Employees"]
