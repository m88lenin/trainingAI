from ai_req_workflow.agents.base import AgentContext
from ai_req_workflow.agents.evidence import source_evidence
import json


SYSTEM_PROMPT = """You are the Coder.
Generate code and tests for the approved proposal.
Return valid JSON with files as an object mapping relative paths to source text,
plus change_rationale. Each rationale item must identify target module/function,
requirement evidence, dependency impact, and why the change belongs in that file."""


class CoderAgent:
    def __init__(self, context: AgentContext):
        self.context = context

    def run(
        self,
        proposal: dict,
        feedback: dict | None = None,
        requirement: dict | None = None,
    ) -> tuple[dict, int]:
        data = {"proposal": proposal, "review_feedback": feedback or {}}
        prompt = "DATA:\n" + json.dumps(data, ensure_ascii=False)
        result, tokens = self.context.generate(prompt, "coder", SYSTEM_PROMPT)
        evidence = []
        for item in proposal.get("evidence", []):
            evidence.append(
                {
                    **item,
                    "claim": f"Code generation basis: {item.get('claim', '')}",
                    "kind": "code_basis",
                }
            )
        for path, text in result.get("files", {}).items():
            evidence.append(
                source_evidence(
                    path,
                    text,
                    "Generated code or test",
                    kind="generated_code",
                )
            )
        result["evidence"] = evidence
        result["change_rationale"] = {
            "proposal": proposal.get("overview", ""),
            "requirement": requirement or {},
            "feedback": feedback or {},
        }
        return result, tokens

    def write_files(self, files: dict) -> list[str]:
        self.context.enforce_role_tools("coder", ("write",))
        written = []
        for relative_path, text in files.items():
            result = self.context.gateway.write_text(relative_path, text)
            written.append(result["path"])
        self.context.trace.record(
            "tool_call",
            agent="coder",
            mcp="filesystem-write-mcp",
            tool="write_text",
            file_count=len(written),
        )
        return written

    def apply_files(self, files: dict) -> list[str]:
        self.context.enforce_role_tools("coder", ("write",))
        applied = []
        for relative_path, text in files.items():
            result = self.context.gateway.apply_text(relative_path, text)
            applied.append(result["path"])
        self.context.trace.record(
            "tool_call",
            agent="coder",
            mcp="filesystem-write-mcp",
            tool="apply_text",
            file_count=len(applied),
        )
        return applied

