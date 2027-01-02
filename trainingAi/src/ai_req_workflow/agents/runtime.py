from pathlib import Path
from ai_req_workflow.agents.base import AgentContext
from ai_req_workflow.agents.codebase_explorer import CodebaseExplorerAgent
from ai_req_workflow.agents.coder import CoderAgent
from ai_req_workflow.agents.evaluator import EvaluatorAgent
from ai_req_workflow.agents.requirement_analyst import RequirementAnalystAgent
from ai_req_workflow.agents.reviewer import ReviewerAgent
from ai_req_workflow.agents.solution_architect import SolutionArchitectAgent
from ai_req_workflow.mcp_servers.gateway import MCPGateway
from ai_req_workflow.observability.trace_logger import TraceLogger
from ai_req_workflow.providers.base import LLMProvider
from ai_req_workflow.agents.delegation import validate_subagent_contract
from ai_req_workflow.agents.subagent_executor import (
    SubagentExecutor,
    SubagentFailure,
    SubagentRequest,
)


class AgentRuntime:
    """Compatibility facade that composes one module per specialized agent."""

    def __init__(
        self,
        root: Path,
        provider: LLMProvider,
        gateway: MCPGateway,
        trace: TraceLogger,
        target_root: Path | None = None,
        output_root: Path | None = None,
    ):
        target_root = target_root or root / "workspace"
        output_root = output_root or root / "output_code"
        context = AgentContext(
            root=root.resolve(),
            target_root=target_root.resolve(),
            output_root=output_root.resolve(),
            provider=provider,
            gateway=gateway,
            trace=trace,
        )
        self.trace = trace
        self.requirement_analyst = RequirementAnalystAgent(context)
        self.codebase_explorer = CodebaseExplorerAgent(context)
        self.solution_architect = SolutionArchitectAgent(context)
        self.evaluator = EvaluatorAgent(context)
        self.coder_agent = CoderAgent(context)
        self.reviewer_agent = ReviewerAgent(context)
        self.subagent_executor = SubagentExecutor(trace)

    def requirement_analysis(self, requirement_path: str) -> tuple[dict, int]:
        validate_subagent_contract(
            "requirement_analyst",
            {"requirement_path": requirement_path},
        )
        delegated = self.subagent_executor.delegate(
            SubagentRequest(
                name="requirement_analyst",
                input_data={"requirement_path": requirement_path},
            ),
            lambda: self.requirement_analyst.run(requirement_path),
        )
        if delegated.status == "fallback":
            raise SubagentFailure(
                f"Requirement Analyst subagent failed: {delegated.error}"
            )
        result, tokens = delegated.output_data, delegated.tokens
        validate_subagent_contract(
            "requirement_analyst",
            {"requirement_path": requirement_path},
            result,
        )
        return result, tokens

    def codebase_analysis(self, query: str | list | None = None) -> tuple[dict, int]:
        return self.codebase_explorer.run(query=query)

    def architect(self, reconciled: dict, answers: dict) -> tuple[dict, int]:
        return self.solution_architect.run(reconciled, answers)

    def evaluate(self, proposal: dict, reconciled: dict) -> tuple[dict, int]:
        return self.evaluator.run(proposal, reconciled)

    def coder(
        self,
        proposal: dict,
        feedback: dict | None = None,
        requirement: dict | None = None,
    ) -> tuple[dict, int]:
        validate_subagent_contract(
            "coder",
            {
                "proposal": proposal,
                "feedback": feedback or {},
                "requirement": requirement or {},
            },
        )
        delegated = self.subagent_executor.delegate(
            SubagentRequest(
                name="coder",
                input_data={
                    "proposal": proposal,
                    "feedback": feedback or {},
                    "requirement": requirement or {},
                },
            ),
            lambda: self.coder_agent.run(proposal, feedback, requirement),
        )
        if delegated.status == "fallback":
            raise SubagentFailure(
                f"Coder subagent failed: {delegated.error}"
            )
        result, tokens = delegated.output_data, delegated.tokens
        validate_subagent_contract(
            "coder",
            {
                "proposal": proposal,
                "feedback": feedback or {},
                "requirement": requirement or {},
            },
            result,
        )
        return result, tokens

    def reviewer(self, files: dict, requirement: dict) -> tuple[dict, int]:
        validate_subagent_contract(
            "reviewer",
            {"files": files, "requirement": requirement},
        )
        delegated = self.subagent_executor.delegate(
            SubagentRequest(
                name="reviewer",
                input_data={"files": files, "requirement": requirement},
            ),
            lambda: self.reviewer_agent.run(files, requirement),
        )
        if delegated.status == "fallback":
            raise SubagentFailure(
                f"Reviewer subagent failed: {delegated.error}"
            )
        result, tokens = delegated.output_data, delegated.tokens
        validate_subagent_contract(
            "reviewer",
            {"files": files, "requirement": requirement},
            result,
        )
        return result, tokens

    def write_files(self, files: dict) -> list[str]:
        return self.coder_agent.write_files(files)

    def apply_files(
        self,
        files: dict,
        approval_token: str | None = None,
    ) -> list[str]:
        return self.coder_agent.apply_files(files, approval_token)
