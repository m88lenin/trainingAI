def compare_to_simple_baseline(
    proposal: dict,
    evaluation: dict,
) -> dict:
    """Compare current orchestrated proposal against a simple overview-only baseline."""
    current_score = float(evaluation.get("score", 0.0))
    simple_baseline_score = 0.5 if proposal.get("overview") else 0.0
    return {
        "baseline_score": simple_baseline_score,
        "orchestrator_score": current_score,
        "orchestrator_gain": current_score - simple_baseline_score,
    }
