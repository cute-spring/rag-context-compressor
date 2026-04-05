from rag_context_compressor.datasets import HotpotQALoader


def test_hotpotqa_loader_maps_supporting_facts(tmp_path):
    dataset_file = tmp_path / "hotpotqa.json"
    dataset_file.write_text(
        (
            '[{'
            '"_id":"5a8b57f25542995d1e6f1371",'
            '"question":"Who can apply for reimbursement?",'
            '"answer":"Full-time employees",'
            '"type":"bridge",'
            '"level":"easy",'
            '"supporting_facts":[["Policy", "Policy"], [0, 1]],'
            '"context":['
            '["Policy",["Full-time employees can apply.","Contractors need HR approval."]],'
            '["Other",["Unrelated sentence."]]'
            ']'
            '}]'
        ),
        encoding="utf-8",
    )

    samples = HotpotQALoader().load(dataset_file)

    assert len(samples) == 1
    sample = samples[0]
    assert sample.dataset == "hotpotqa"
    assert sample.gold_answer == "Full-time employees"
    assert len(sample.gold_evidence) == 2
    assert sample.qrels[0].score == 1
    assert sample.documents[0].passages[0].text == "Full-time employees can apply."


def test_hotpotqa_loader_supports_huggingface_style_records(tmp_path):
    dataset_file = tmp_path / "hotpotqa_hf.json"
    dataset_file.write_text(
        (
            '[{'
            '"id":"hf-001",'
            '"question":"Who can apply for reimbursement?",'
            '"answer":"Full-time employees",'
            '"type":"bridge",'
            '"level":"easy",'
            '"supporting_facts":{"title":["Policy"],"sent_id":[0]},'
            '"context":{"title":["Policy"],"sentences":[["Full-time employees can apply.","Contractors need HR approval."]]}'
            '}]'
        ),
        encoding="utf-8",
    )

    samples = HotpotQALoader().load(dataset_file)

    assert len(samples) == 1
    sample = samples[0]
    assert sample.sample_id == "hf-001"
    assert sample.gold_evidence[0].text == "Full-time employees can apply."
