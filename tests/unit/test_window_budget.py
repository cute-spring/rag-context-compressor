from rag_context_compressor.core.budget import WindowBudgetPolicy


def test_window_budget_policy_returns_information_defaults():
    policy = WindowBudgetPolicy()

    budget = policy.for_intent("INTENT_INFORMATION")

    assert budget.relevance_threshold == 0.60
    assert budget.window_cap == 8


def test_window_budget_policy_returns_policy_safe_defaults():
    policy = WindowBudgetPolicy()

    budget = policy.for_intent("INTENT_POLICY")

    assert budget.relevance_threshold == 0.65
    assert budget.window_cap == 10
    assert budget.keep_neighbor_bias == "higher"
