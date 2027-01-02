from pathlib import Path
import json
from ai_req_workflow.agents.evaluation import pass_at_k, pass_k


ROOT = Path(__file__).resolve().parents[1]


def test_agent_pass_k_metrics():
    rows = [
        json.loads(line)
        for line in (ROOT / "evals" / "agent_passk.jsonl")
        .read_text(encoding="utf-8")
        .splitlines()
        if line.strip()
    ]
    for row in rows:
        runs = row["runs"]
        successes = sum(runs)
        assert pass_k(successes, len(runs), row["k"]) == 1.0
        assert pass_at_k(successes, len(runs), row["k"]) == 1.0
