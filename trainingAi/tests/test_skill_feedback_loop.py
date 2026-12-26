from pathlib import Path
import json
from ai_req_workflow.skills.runtime import load_skill
from ai_req_workflow.skills.workflow import execute_skill_workflow


def test_skill_workflow_has_ordered_steps_and_feedback_gate():
    root = Path(__file__).resolve().parents[1]
    skill = load_skill(root / "skills" / "clarify-requirement" / "SKILL.md")
    result = execute_skill_workflow(skill, {"reconciled": {}, "paused": False})
    assert result["skill_trace"]
    assert result["paused"] is True
    assert result["stored"] is True
    assert [step["step"] for step in result["skill_trace"]] == list(
        range(1, len(result["skill_trace"]) + 1)
    )


def test_feedback_loop_evidence_contains_fail_fix_pass():
    root = Path(__file__).resolve().parents[1]
    events = json.loads(
        (root / "evidence" / "skill_feedback_loop_trace.json").read_text(
            encoding="utf-8"
        )
    )
    review_events = [event for event in events if event["event"] == "review"]
    assert review_events[0]["passed"] is False
    assert review_events[-1]["passed"] is True
    assert any(event.get("retry") == 2 for event in events)
