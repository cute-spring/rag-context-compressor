from rag_context_compressor.core.types import EnhancementDecision


def test_enhancement_decision_contract_is_minimal_and_structured():
    decision = EnhancementDecision(
        should_enhance=True,
        reason="missing constraints",
        action="upgrade",
        override_window_cap=5,
    )

    assert decision.should_enhance is True
    assert decision.action == "upgrade"
    assert decision.override_window_cap == 5
