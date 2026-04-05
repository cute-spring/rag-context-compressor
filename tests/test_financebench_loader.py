from rag_context_compressor.datasets import FinanceBenchLoader


def test_financebench_loader_maps_evidence(tmp_path):
    dataset_file = tmp_path / "financebench.jsonl"
    dataset_file.write_text(
        (
            '{"financebench_id":"financebench_id_00001",'
            '"company":"3M",'
            '"doc_name":"3M_2018_10K",'
            '"question_type":"metrics-generated",'
            '"question_reasoning":"Information extraction",'
            '"question":"What is the FY2018 capital expenditure amount for 3M?",'
            '"answer":"$1577.00",'
            '"justification":"The line item was Purchases of property, plant and equipment.",'
            '"dataset_subset_label":"OPEN_SOURCE",'
            '"evidence":[{"evidence_text":"Purchases of property, plant and equipment (PP&E): $1,577"}],'
            '"doc_link":"https://example.com/3m.pdf",'
            '"doc_type":"10k",'
            '"doc_period":2018,'
            '"gics_sector":"Industrials"}\n'
        ),
        encoding="utf-8",
    )

    samples = FinanceBenchLoader().load(dataset_file)

    assert len(samples) == 1
    sample = samples[0]
    assert sample.dataset == "financebench"
    assert sample.gold_answer == "$1577.00"
    assert sample.documents[0].title == "3M_2018_10K"
    assert sample.gold_evidence[0].text.startswith("Purchases of property")
    assert sample.qrels[0].doc_id == "3M_2018_10K"
