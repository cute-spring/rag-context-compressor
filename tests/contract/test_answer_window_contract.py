from rag_context_compressor.core.contracts import AnswerWindowBuilder
from rag_context_compressor.core.types import AnswerWindowItem, FinalWindow


def test_answer_window_contract_keeps_user_metadata_isolated():
    builder = AnswerWindowBuilder()
    window = FinalWindow(
        query_id="q1",
        query="Who can apply?",
        intent="INTENT_INFORMATION",
        window_mode="core",
        window_text="Employees can apply.",
        items=[
            AnswerWindowItem(
                item_id="item-1",
                doc_id="doc-1",
                chunk_id="chunk-1",
                passage_id="p0",
                title="Policy",
                passage_text="Employees can apply.",
                chunk_metadata={"section": "eligibility"},
                passage_metadata={"position": 0},
                user_metadata={"tenant": "acme"},
            )
        ],
        trace={"judge_status": "pass"},
    )

    payload = builder.build(window)

    assert payload["contract_version"] == "answer-window.v2"
    assert payload["items"][0]["chunk_metadata"]["section"] == "eligibility"
    assert payload["items"][0]["passage_metadata"]["position"] == 0
    assert payload["items"][0]["user_metadata"] == {"tenant": "acme"}
