from ai_req_workflow.orchestrator.evaluation import compare_to_simple_baseline


def test_orchestrator_current_score_beats_simple_baseline():
    comparison = compare_to_simple_baseline(
        {"overview": "Implement requirement"},
        {"score": 1.0},
    )
    assert comparison["baseline_score"] == 0.5
    assert comparison["orchestrator_score"] == 1.0
    assert comparison["orchestrator_gain"] == 0.5
