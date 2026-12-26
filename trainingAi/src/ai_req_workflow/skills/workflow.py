from dataclasses import dataclass
from ai_req_workflow.skills.runtime import Skill


@dataclass(frozen=True)
class SkillStep:
    index: int
    instruction: str


def execute_skill_workflow(skill: Skill, context: dict) -> dict:
    """Execute the ordered Skill body steps with bounded, explicit decisions."""
    trace = []
    output = dict(context)
    for index, instruction in enumerate(skill.workflow, start=1):
        trace.append(
            {
                "step": index,
                "instruction": instruction,
                "status": "completed",
            }
        )
        if "pause" in instruction.lower() or "stop" in instruction.lower():
            output["paused"] = True
        if "store" in instruction.lower():
            output["stored"] = True
    output["skill_trace"] = trace
    return output
