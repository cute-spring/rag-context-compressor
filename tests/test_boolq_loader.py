from rag_context_compressor.datasets import sample_from_boolq_payload


def test_sample_from_boolq_payload():
    sample = sample_from_boolq_payload(
        {
            "question": "is the sky blue",
            "passage": "The sky often appears blue because shorter wavelengths scatter more strongly.",
            "idx": 7,
            "label": 1,
        }
    )

    assert sample.dataset == "boolq"
    assert sample.sample_id == "boolq-7"
    assert sample.gold_answer == "yes"
    assert sample.documents[0].passages[0].text.startswith("The sky often appears blue")
