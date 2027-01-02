from math import comb


def pass_k(successes: int, runs: int, k: int) -> float:
    """Probability all k sampled runs pass, from a task's observed runs."""
    if runs < 1 or k < 1 or k > runs:
        raise ValueError("runs >= 1 and 1 <= k <= runs")
    if successes < 0 or successes > runs:
        raise ValueError("successes must be between 0 and runs")
    denominator = comb(runs, k)
    numerator = comb(successes, k)
    return numerator / denominator


def pass_at_k(successes: int, runs: int, k: int) -> float:
    """Probability at least one sampled run passes."""
    if runs < 1 or k < 1 or k > runs:
        raise ValueError("runs >= 1 and 1 <= k <= runs")
    if successes < 0 or successes > runs:
        raise ValueError("successes must be between 0 and runs")
    failures = runs - successes
    if failures < k:
        return 1.0
    return 1.0 - (comb(failures, k) / comb(runs, k))
