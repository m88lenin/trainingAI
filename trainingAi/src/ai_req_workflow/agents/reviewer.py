from ai_req_workflow.agents.base import AgentContext
from ai_req_workflow.agents.evidence import source_evidence
import json
import subprocess
import sys


SYSTEM_PROMPT = """You are the Reviewer.
Review generated code against the original requirement.
Return valid JSON with passed, issues, suggested_fixes, and evidence.
Evidence must cite generated file lines and explain any failed requirement
or verification check."""


class ReviewerAgent:
    def __init__(self, context: AgentContext):
        self.context = context

    def run(self, files: dict, requirement: dict) -> tuple[dict, int]:
        data = {"files": files, "requirement": requirement}
        result, tokens = self.context.generate_scoped(
            data,
            agent="reviewer",
            agent_system_prompt=SYSTEM_PROMPT,
            required_fields=("files", "requirement"),
            max_context_tokens=1200,
        )
        verification = self._verify_target()
        result["verification"] = verification
        result["passed"] = bool(result.get("passed")) and verification["passed"]
        result["evidence"] = [
            source_evidence(
                path,
                text,
                "Reviewer checked this generated file",
                kind="review_target",
            )
            for path, text in files.items()
        ]
        for name, check in verification["checks"].items():
            result["evidence"].append(
                {
                    "source": f"verification:{name}",
                    "line_start": 1,
                    "line_end": 1,
                    "claim": f"{name} {'passed' if check['passed'] else 'failed'}",
                    "excerpt": check["stderr"] or check["stdout"] or "No output",
                    "kind": "verification",
                }
            )
        return result, tokens

    def _verify_target(self) -> dict:
        self.context.enforce_role_tools("reviewer", ("execute",))
        target = self.context.output_root
        checks = {}
        for name, command in (
            ("compile", [sys.executable, "-m", "compileall", "-q", "."]),
            ("pytest", [sys.executable, "-m", "pytest", "-q"]),
        ):
            try:
                completed = subprocess.run(
                    command,
                    cwd=target,
                    capture_output=True,
                    text=True,
                    timeout=120,
                    check=False,
                )
                checks[name] = {
                    "passed": completed.returncode == 0,
                    "return_code": completed.returncode,
                    "stdout": completed.stdout[-4000:],
                    "stderr": completed.stderr[-4000:],
                }
            except (OSError, subprocess.TimeoutExpired) as exc:
                checks[name] = {
                    "passed": False,
                    "return_code": None,
                    "stdout": "",
                    "stderr": str(exc),
                }
        return {
            "passed": all(check["passed"] for check in checks.values()),
            "checks": checks,
        }
