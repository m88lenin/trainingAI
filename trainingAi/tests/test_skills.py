from pathlib import Path
from ai_req_workflow.skills.runtime import load_skill, skill_triggered


ROOT = Path(__file__).resolve().parents[1]


def test_clarify_skill_trigger():
    skill = load_skill(ROOT / "skills" / "clarify-requirement" / "SKILL.md")
    assert skill_triggered(skill, "clarify requirement")


def test_tech_proposal_skill_trigger():
    skill = load_skill(ROOT / "skills" / "tech-proposal" / "SKILL.md")
    assert skill_triggered(skill, "create technical proposal")

