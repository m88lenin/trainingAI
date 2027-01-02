from ai_req_workflow.agents.base import AgentContext
from ai_req_workflow.agents.evidence import source_evidence
from ai_req_workflow.agents.loop import run_bounded_agent_loop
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
        data = {
            "proposal": proposal,
            "review_feedback": feedback or {},
            "requirement": requirement or {},
        }
        prompt = "DATA:\n" + json.dumps(data, ensure_ascii=False)
        loop_result = run_bounded_agent_loop(
            lambda: self.context.generate_scoped(
                data,
                agent="coder",
                agent_system_prompt=SYSTEM_PROMPT,
                required_fields=("proposal", "review_feedback", "requirement"),
                max_context_tokens=1200,
            ),
            max_attempts=3,
            stop=lambda value: isinstance(value[0].get("files"), dict),
        )
        result, tokens = loop_result.value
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
        try:
            self.context._hooks().enforce_code_rules(result.get("files", {}))
        except ValueError as exc:
            self.context.trace.record(
                "guardrail_blocked",
                agent="coder",
                action="generated_code",
                reason=str(exc),
            )
            raise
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

    def apply_files(
        self,
        files: dict,
        approval_token: str | None = None,
    ) -> list[str]:
        if approval_token is None:
            self.context.trace.record(
                "guardrail_blocked",
                agent="coder",
                action="apply_text",
                reason="approval_capability_missing",
            )
            raise PermissionError("Apply requires approval capability")
        self.context.enforce_role_tools("coder", ("write",))
        applied = []
        for relative_path, text in files.items():
            result = self.context.gateway.apply_text(
                relative_path,
                text,
                approval_token=approval_token,
            )
            applied.append(result["path"])
        self.context.trace.record(
            "tool_call",
            agent="coder",
            mcp="filesystem-write-mcp",
            tool="apply_text",
            file_count=len(applied),
        )
        return applied

