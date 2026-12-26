from ai_req_workflow.agents.base import AgentContext
from ai_req_workflow.agents.evidence import source_evidence
import json


SYSTEM_PROMPT = """You are the Solution Architect.
Create a technical proposal from reconciled requirements, codebase findings,
and user clarification answers.
Return valid JSON with overview, architecture, files_to_create,
files_to_modify, test_plan, requirement_coverage, risks, impact_analysis,
and evidence. Each impact item must identify module, dependency, affected
flow, and source evidence."""


class SolutionArchitectAgent:
    def __init__(self, context: AgentContext):
        self.context = context

    def run(self, reconciled: dict, answers: dict) -> tuple[dict, int]:
        prompt = "DATA:\n" + json.dumps(
            {"reconciled": reconciled, "answers": answers},
            ensure_ascii=False,
        )
        result, tokens = self.context.generate(
            prompt,
            "solution_architect",
            SYSTEM_PROMPT,
        )
        evidence = []
        requirement = reconciled.get("requirement", {})
        for item in requirement.get("evidence", []):
            evidence.append(
                {
                    **item,
                    "claim": f"Proposal basis: {item.get('claim', '')}",
                    "kind": "proposal_basis",
                }
            )
        for item in reconciled.get("codebase", {}).get("evidence", []):
            evidence.append(
                {
                    **item,
                    "claim": f"Codebase impact basis: {item.get('claim', '')}",
                    "kind": "proposal_basis",
                }
            )
        result["evidence"] = evidence
        result.setdefault("impact_analysis", [])
        return result, tokens

