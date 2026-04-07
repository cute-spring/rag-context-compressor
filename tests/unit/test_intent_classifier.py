from rag_context_compressor.core.intent import IntentClassifier


def test_intent_classifier_returns_single_label_for_policy_query():
    classifier = IntentClassifier()

    result = classifier.classify("合同工是否需要审批，是否有例外？")

    assert result.intent == "INTENT_POLICY"
    assert result.secondary_intents == []


def test_intent_classifier_prefers_procedure_for_step_by_step_query():
    classifier = IntentClassifier()

    result = classifier.classify("报销的具体步骤是什么？")

    assert result.intent == "INTENT_PROCEDURE"
