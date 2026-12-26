from pathlib import Path
import json
from ai_req_workflow.skills.runtime import load_skill, skill_triggered


ROOT = Path(__file__).resolve().parents[1]


def test_skill_trigger_precision_recall():
    clarify = load_skill(ROOT / "skills" / "clarify-requirement" / "SKILL.md")
    proposal = load_skill(ROOT / "skills" / "tech-proposal" / "SKILL.md")
    rows = [
        json.loads(line)
        for line in (ROOT / "evals" / "skill_trigger_labels.jsonl")
        .read_text(encoding="utf-8")
        .splitlines()
        if line.strip()
    ]
    predicted = []
    for row in rows:
        if skill_triggered(clarify, row["prompt"]):
            predicted.append("clarify-requirement")
        elif skill_triggered(proposal, row["prompt"]):
            predicted.append("tech-proposal")
        else:
            predicted.append("none")

    correct = sum(actual == expected for actual, expected in zip(predicted, [r["expected"] for r in rows]))
    precision = correct / len(rows)
    recall = correct / len(rows)
    false_positive = sum(
        actual != "none" and expected == "none"
        for actual, expected in zip(predicted, [r["expected"] for r in rows])
    ) / len(rows)
    assert precision >= 0.90
    assert recall >= 0.90
    assert false_positive <= 0.10
