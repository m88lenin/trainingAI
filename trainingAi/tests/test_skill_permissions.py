from pathlib import Path
import pytest
from ai_req_workflow.skills.runtime import (
    enforce_allowed_tools,
    load_skill,
)


def test_skill_permissions_are_enforced():
    root = Path(__file__).resolve().parents[1]
    skill = load_skill(root / "skills" / "clarify-requirement" / "SKILL.md")
    enforce_allowed_tools(skill, ("read", "state", "interrupt"))
    with pytest.raises(PermissionError):
        enforce_allowed_tools(skill, ("write",))
