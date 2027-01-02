from dataclasses import dataclass
from typing import Callable
from ai_req_workflow.agents.delegation import (
    SUBAGENT_CONTRACTS,
    validate_subagent_contract,
)


@dataclass(frozen=True)
class SubagentRequest:
    name: str
    input_data: dict


@dataclass(frozen=True)
class SubagentResult:
    name: str
    output_data: dict
    tokens: int
    status: str
    error: str | None = None


class SubagentFailure(RuntimeError):
    pass


class SubagentExecutor:
    """Logical isolated runtime boundary for delegated Agent work."""

    def __init__(self, trace):
        self.trace = trace

    def delegate(
        self,
        request: SubagentRequest,
        execute: Callable[[], tuple[dict, int]],
    ) -> SubagentResult:
        name = request.name
        validate_subagent_contract(name, request.input_data)
        self.trace.record(
            "subagent_started",
            subagent=name,
            input_fields=list(request.input_data),
        )
        try:
            output, tokens = execute()
            validate_subagent_contract(name, request.input_data, output)
            self.trace.record(
                "subagent_completed",
                subagent=name,
                output_fields=list(output),
                tokens=tokens,
            )
            return SubagentResult(
                name=name,
                output_data=output,
                tokens=tokens,
                status="completed",
            )
        except Exception as exc:
            self.trace.record(
                "subagent_failed",
                subagent=name,
                error_type=type(exc).__name__,
                error=str(exc),
            )
            fallback = self._fallback(name)
            return SubagentResult(
                name=name,
                output_data=fallback,
                tokens=0,
                status="fallback",
                error=str(exc),
            )

    @staticmethod
    def _fallback(name: str) -> dict:
        if name == "requirement_analyst":
            return {
                "functional_requirements": [],
                "ambiguities": ["Subagent execution failed"],
                "evidence": [],
                "subagent_status": "fallback",
            }
        if name == "coder":
            return {
                "files": {},
                "change_rationale": {},
                "subagent_status": "fallback",
            }
        if name == "reviewer":
            return {
                "passed": False,
                "issues": ["Subagent execution failed"],
                "evidence": [],
                "subagent_status": "fallback",
            }
        contract = SUBAGENT_CONTRACTS[name]
        return {
            field: {}
            for field in contract.output_fields
        } | {"subagent_status": "fallback"}
