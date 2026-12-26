from ai_req_workflow.agents.base import AgentContext
import json


SYSTEM_PROMPT = """You are the Proposal Evaluator.
Check whether the proposal covers the approved requirements.
Return valid JSON with passed, coverage, missing_items, and score."""


class EvaluatorAgent:
    def __init__(self, context: AgentContext):
        self.context = context

    def run(self, proposal: dict, reconciled: dict) -> tuple[dict, int]:
        prompt = "DATA:\n" + json.dumps(
            {"proposal": proposal, "requirements": reconciled["requirement"]},
            ensure_ascii=False,
        )
        return self.context.generate(prompt, "evaluator", SYSTEM_PROMPT)

