from rag_context_compressor.strategies.answer_synthesis import RuleBasedAnswerSynthesizer


def test_rule_based_synthesizer_extracts_subject_phrase():
    synthesizer = RuleBasedAnswerSynthesizer()

    answer = synthesizer.synthesize(
        query="Who can apply for reimbursement?",
        evidence_text="Full-time employees can apply for reimbursement.",
    )

    assert answer == "Full-time employees"


def test_rule_based_synthesizer_extracts_money_amount():
    synthesizer = RuleBasedAnswerSynthesizer()

    answer = synthesizer.synthesize(
        query="What is the FY2018 capital expenditure amount for 3M?",
        evidence_text="Purchases of property, plant and equipment (PP&E): $1,577",
    )

    assert answer == "$1577.00"
