import time
from ai_req_workflow.observability.event_schema import failure_mode_for
from langgraph.types import interrupt
from ai_req_workflow.agents.runtime import AgentRuntime
from ai_req_workflow.config import Settings
from ai_req_workflow.orchestrator.reconciliation import reconcile_results
from ai_req_workflow.orchestrator.state import WorkflowState
from ai_req_workflow.skills.runtime import (
    enforce_allowed_tools,
    load_skill,
    skill_triggered,
)
from ai_req_workflow.skills.workflow import execute_skill_workflow
from ai_req_workflow.orchestrator.evaluation import compare_to_simple_baseline
from ai_req_workflow.guardrails.approval import ApprovalCapabilityStore
from ai_req_workflow.guardrails.input_sanitizer import read_and_sanitize
from ai_req_workflow.agents.subagent_executor import SubagentFailure


class WorkflowNodes:
    """Node implementations used by the LangGraph orchestrator."""

    def __init__(self, runtime: AgentRuntime, settings: Settings):
        self.runtime = runtime
        self.settings = settings

    def requirement_agent(self, state: WorkflowState) -> dict:
        try:
            result, tokens = self.runtime.requirement_analysis(
                state["requirement_path"]
            )
        except SubagentFailure as exc:
            self.runtime.trace.record(
                "subagent_parent_fallback",
                subagent="requirement_analyst",
                error=str(exc),
            )
            raise RuntimeError(
                "Requirement Analyst subagent failed; parent workflow stopped"
            ) from exc
        self.runtime.trace.record(
            "agent_step",
            agent="requirement_analyst",
            phase="phase_1",
        )
        return {
            "requirement_analysis": result,
            "step_count": 1,
            "token_count": tokens,
        }

    def codebase_agent(self, state: WorkflowState) -> dict:
        requirement = read_and_sanitize(
            self.settings.root / state["requirement_path"]
        )
        result, tokens = self.runtime.codebase_analysis(
            query=requirement.text,
        )
        self.runtime.trace.record(
            "agent_step",
            agent="codebase_explorer",
            phase="phase_1",
        )
        return {
            "codebase_analysis": result,
            "step_count": 1,
            "token_count": tokens,
        }

    def reconcile(self, state: WorkflowState) -> dict:
        result = reconcile_results(
            state["requirement_analysis"],
            state["codebase_analysis"],
        )
        self.runtime.trace.record(
            "result_reconciliation",
            conflicts=result["conflicts"],
            phase="phase_1",
        )
        return {"reconciled": result, "step_count": 1}

    def requirement_review(self, state: WorkflowState) -> dict:
        decision = interrupt(
            {
                "kind": "requirement_review",
                "requirement_analysis": state["requirement_analysis"],
                "codebase_analysis": state["codebase_analysis"],
                "reconciled": state["reconciled"],
            }
        )
        decision = str(decision).lower()
        self.runtime.trace.record(
            "important_decision",
            decision="requirement_review",
            value=decision,
        )
        return {"review_decision": decision, "step_count": 1}

    def clarify(self, state: WorkflowState) -> dict:
        skill_path = self.settings.root / "skills" / "clarify-requirement" / "SKILL.md"
        skill = load_skill(skill_path)
        if not skill_triggered(skill, "clarify requirement"):
            raise RuntimeError("Clarify skill trigger did not match")
        enforce_allowed_tools(skill, ("read", "state", "interrupt"))
        skill_context = execute_skill_workflow(
            skill,
            {
                "reconciled": state["reconciled"],
                "paused": False,
                "stored": False,
            },
        )
        self.runtime.trace.record("skill_trigger", skill=skill.name, phase="phase_2")
        self.runtime.trace.record(
            "skill_workflow",
            skill=skill.name,
            steps=skill_context["skill_trace"],
        )
        if state.get("clarification_answers"):
            return {"clarification_answers": state["clarification_answers"], "step_count": 1}
        answers = interrupt(
            {
                "kind": "clarification",
                "questions": state["reconciled"]["clarifying_questions"],
            }
        )
        return {"clarification_answers": answers, "step_count": 1}

    def architect(self, state: WorkflowState) -> dict:
        skill_path = self.settings.root / "skills" / "tech-proposal" / "SKILL.md"
        skill = load_skill(skill_path)
        if not skill_triggered(skill, "technical proposal"):
            raise RuntimeError("Tech proposal skill trigger did not match")
        enforce_allowed_tools(skill, ("read", "state", "interrupt"))
        skill_context = execute_skill_workflow(
            skill,
            {
                "reconciled": state["reconciled"],
                "answers": state["clarification_answers"],
                "paused": False,
                "stored": False,
            },
        )
        self.runtime.trace.record(
            "skill_workflow",
            skill=skill.name,
            steps=skill_context["skill_trace"],
        )
        self.runtime.trace.record("skill_trigger", skill=skill.name, phase="phase_3")
        proposal, tokens = self.runtime.architect(
            state["reconciled"],
            state["clarification_answers"],
        )
        return {"proposal": proposal, "step_count": 1, "token_count": tokens}

    def evaluate(self, state: WorkflowState) -> dict:
        evaluation, tokens = self.runtime.evaluate(
            state["proposal"],
            state["reconciled"],
        )
        self.runtime.trace.record(
            "evaluation",
            passed=evaluation.get("passed"),
            score=evaluation.get("score"),
            phase="phase_3",
        )
        comparison = compare_to_simple_baseline(
            state["proposal"],
            evaluation,
        )
        evaluation.update(comparison)
        self.runtime.trace.record(
            "orchestrator_comparison",
            baseline_score=comparison["baseline_score"],
            orchestrator_score=comparison["orchestrator_score"],
            gain=comparison["orchestrator_gain"],
            phase="phase_3",
        )
        return {"evaluation": evaluation, "step_count": 1, "token_count": tokens}

    def proposal_review(self, state: WorkflowState) -> dict:
        decision = interrupt(
            {
                "kind": "proposal_review",
                "proposal": state["proposal"],
                "evaluation": state["evaluation"],
                "evidence": state["proposal"].get("evidence", []),
            }
        )
        decision = str(decision).lower()
        self.runtime.trace.record(
            "important_decision",
            decision="proposal_review",
            value=decision,
        )
        return {"review_decision": decision, "step_count": 1}

    def coder(self, state: WorkflowState) -> dict:
        try:
            result, tokens = self.runtime.coder(
                state["proposal"],
                feedback=state.get("review"),
                requirement=state.get("requirement_analysis"),
            )
        except SubagentFailure as exc:
            self.runtime.trace.record(
                "subagent_parent_fallback",
                subagent="coder",
                error=str(exc),
            )
            raise RuntimeError(
                "Coder subagent failed; parent workflow stopped"
            ) from exc
        self.runtime.trace.record("agent_step", agent="coder", phase="phase_4")
        return {
            "generated_files": result.get("files", {}),
            "generated_evidence": result.get("evidence", []),
            "change_rationale": result.get("change_rationale", {}),
            "retry_count": state.get("retry_count", 0) + 1,
            "step_count": 1,
            "token_count": tokens,
        }

    def reviewer(self, state: WorkflowState) -> dict:
        try:
            result, tokens = self.runtime.reviewer(
                state["generated_files"],
                state["requirement_analysis"],
            )
        except SubagentFailure as exc:
            self.runtime.trace.record(
                "subagent_parent_fallback",
                subagent="reviewer",
                error=str(exc),
            )
            raise RuntimeError(
                "Reviewer subagent failed; parent workflow stopped"
            ) from exc
        self.runtime.trace.record(
            "review",
            passed=result.get("passed"),
            issues=result.get("issues", []),
            phase="phase_4",
        )
        return {
            "review": result,
            "review_evidence": result.get("evidence", []),
            "step_count": 1,
            "token_count": tokens,
        }

    def write_output(self, state: WorkflowState) -> dict:
        written = self.runtime.write_files(state["generated_files"])
        return {"written_files": written, "status": "generated", "step_count": 1}

    def code_review(self, state: WorkflowState) -> dict:
        decision = interrupt(
            {
                "kind": "code_review",
                "generated_files": state["generated_files"],
                "review": state["review"],
                "change_rationale": state.get("change_rationale", {}),
                "evidence": state.get("generated_evidence", [])
                + state.get("review_evidence", []),
                "written_files": state["written_files"],
            }
        )
        decision = str(decision).lower()
        self.runtime.trace.record(
            "important_decision",
            decision="code_review",
            value=decision,
        )
        return {"review_decision": decision, "step_count": 1}

    def apply_output(self, state: WorkflowState) -> dict:
        store = ApprovalCapabilityStore(self.settings.root)
        capability = store.issue(
            state["run_id"],
            state["generated_files"],
        )
        applied = self.runtime.apply_files(
            state["generated_files"],
            approval_token=capability.token,
        )
        store.consume(
            state["run_id"],
            capability.token,
            state["generated_files"],
        )
        self.runtime.trace.record(
            "approval_capability_consumed",
            run_id=state["run_id"],
            file_count=len(state["generated_files"]),
        )
        self.runtime.trace.record(
            "apply_approved_code",
            file_count=len(applied),
            phase="phase_4",
        )
        return {"applied_files": applied, "step_count": 1}

    def complete(self, state: WorkflowState) -> dict:
        return {"status": "completed", "step_count": 1}

    def route_requirement_review(self, state: WorkflowState) -> str:
        return "clarify" if state["review_decision"] == "approve" else "end"

    def route_proposal_review(self, state: WorkflowState) -> str:
        return "coder" if state["review_decision"] == "approve" else "end"

    def route_code_review(self, state: WorkflowState) -> str:
        if state["review_decision"] == "retry":
            elapsed = time.monotonic() - state["started_at"]
            if state["retry_count"] >= self.settings.max_retries:
                self.runtime.trace.record_failure(
                    "budget_exceeded",
                    "RetryBudgetExceeded",
                    "max_retries reached",
                    retry_count=state["retry_count"],
                )
                return "end"
            if (
                state["step_count"] >= self.settings.max_steps
                or elapsed >= self.settings.timeout_seconds
            ):
                self.runtime.trace.record(
                    "budget_exceeded",
                    step_count=state["step_count"],
                    elapsed_seconds=elapsed,
                )
                self.runtime.trace.record_failure(
                    failure_mode_for("budget", "timeout or step budget"),
                    "BudgetExceeded",
                    "step/time budget exceeded",
                    step_count=state["step_count"],
                    elapsed_seconds=elapsed,
                )
                return "end"
            return "coder"
        if state["review_decision"] != "approve":
            return "end"
        if not state["review"].get("passed"):
            return "end"
        return "apply"

