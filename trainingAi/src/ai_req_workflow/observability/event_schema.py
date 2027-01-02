from dataclasses import dataclass


FAILURE_MODES = {
    "provider_error": "LLM provider request/response failed",
    "schema_error": "LLM output missing required schema",
    "permission_denied": "Tool/skill permission denied",
    "path_escape": "Filesystem path escaped allowed root",
    "approval_missing": "Irreversible action lacks approval capability",
    "approval_reused": "Approval capability already consumed",
    "subagent_failed": "Subagent contract/execution failed",
    "budget_exceeded": "Step/retry/time budget exceeded",
    "verification_failed": "Compile/test verification failed",
    "tool_error": "MCP/tool execution failed",
}


@dataclass(frozen=True)
class ObservabilityEvent:
    event: str
    phase: str
    run_id: str
    agent: str
    status: str
    failure_mode: str | None = None
    latency_ms: float | None = None
    input_tokens: int | None = None
    output_tokens: int | None = None
    cost_usd: float | None = None


def failure_mode_for(error_type: str, message: str = "") -> str:
    lower = f"{error_type} {message}".lower()
    if "approval" in lower and "consumed" in lower:
        return "approval_reused"
    if "approval" in lower or "capability" in lower:
        return "approval_missing"
    if "permission" in lower or "denied" in lower:
        return "permission_denied"
    if "outside" in lower or "escape" in lower:
        return "path_escape"
    if "schema" in lower or "missing required fields" in lower:
        return "schema_error"
    if "subagent" in lower:
        return "subagent_failed"
    if "budget" in lower or "timeout" in lower:
        return "budget_exceeded"
    if "pytest" in lower or "compile" in lower:
        return "verification_failed"
    if "tool" in lower or "mcp" in lower:
        return "tool_error"
    return "provider_error"
