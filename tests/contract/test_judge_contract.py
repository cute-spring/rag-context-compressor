from rag_context_compressor.judge.protocol import JudgeRequest, JudgeResponse


def test_judge_request_contract_contains_required_fields():
    request = JudgeRequest(
        query="Who can apply?",
        intent="INTENT_POLICY",
        original_chunks=["Employees can apply.", "Contractors need approval."],
        candidate_window="Employees can apply. Contractors need approval.",
    )

    assert request.intent == "INTENT_POLICY"
    assert len(request.original_chunks) == 2


def test_judge_response_contract_contains_fail_soft_fields():
    response = JudgeResponse(
        verdict="PASS",
        judge_status="pass",
        window_is_adequate="yes",
        key_information_missing="no",
        redundancy_level="low",
        intent_fit="good",
        adjustment_needed="no",
        reason="window is sufficient",
    )

    assert response.verdict == "PASS"
    assert response.judge_status == "pass"
