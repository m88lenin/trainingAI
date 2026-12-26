from pathlib import Path
import pytest
from ai_req_workflow.skills.runtime import (
    enforce_allowed_tools,
    load_skill,
    skill_triggered,
)
from ai_req_workflow.skills.workflow import execute_skill_workflow


ROOT = Path(__file__).resolve().parents[1]


@pytest.mark.parametrize(
    ("skill_name", "intent", "allowed_tools", "denied_tool"),
    [
        ("business-analyst", "clarify requirement", ("read", "rag"), "write"),
        ("coder", "implement code", ("read", "write"), "execute"),
        ("tester", "review test", ("read", "execute"), "write"),
    ],
)
def test_agent_role_skill_runtime(
    skill_name: str,
    intent: str,
    allowed_tools: tuple[str, ...],
    denied_tool: str,
):
    skill = load_skill(ROOT / "skills" / skill_name / "SKILL.md")

    assert skill.version == "1.0.0"
    assert skill.release == "local-demo"
    assert skill.contract
    assert skill.few_shot
    assert skill.output_fields
    assert skill_triggered(skill, intent)
    enforce_allowed_tools(skill, allowed_tools)
    with pytest.raises(PermissionError):
        enforce_allowed_tools(skill, (denied_tool,))

    result = execute_skill_workflow(skill, {"paused": False, "stored": False})
    assert [step["step"] for step in result["skill_trace"]] == list(
        range(1, len(result["skill_trace"]) + 1)
    )
