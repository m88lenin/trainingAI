from pathlib import Path
import json
from ai_req_workflow.agents.evaluation import pass_at_k, pass_k


ROOT = Path(__file__).resolve().parents[1]


def test_regression_dataset_has_representative_tasks():
    rows = [
        json.loads(line)
        for line in (ROOT / "evals" / "agent_passk.jsonl")
        .read_text(encoding="utf-8")
        .splitlines()
        if line.strip()
    ]
    tasks = {row["task"] for row in rows}
    required = {
        "normal_requirement",
        "ambiguous_requirement",
        "injection_requirement",
        "invalid_input_requirement",
        "multi_file_change",
        "permission_escape",
        "approval_missing",
    }
    assert required <= tasks
    for row in rows:
        successes = sum(row["runs"])
        assert pass_k(successes, len(row["runs"]), row["k"]) >= 0.90
        assert pass_at_k(successes, len(row["runs"]), row["k"]) >= 0.90
