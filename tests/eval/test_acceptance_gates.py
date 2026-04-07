from rag_context_compressor.runtime.acceptance import AcceptanceGateEvaluator


def test_acceptance_gate_thresholds_match_current_project_defaults():
    evaluator = AcceptanceGateEvaluator()

    thresholds = evaluator.thresholds()

    assert thresholds["token_reduction_min"] == 0.25
    assert thresholds["filtered_better_or_tie_min"] == 0.80
    assert thresholds["filtered_worse_max"] == 0.10
