from argparse import ArgumentParser
from pathlib import Path
import json
import time
from uuid import uuid4
from ai_req_workflow.config import Settings
from ai_req_workflow.orchestrator.workflow import (
    build_graph,
    run_graph,
    resume_graph,
    get_graph_state,
)
from ai_req_workflow.orchestrator.plan_store import WorkflowPlan, WorkflowPlanStore
from ai_req_workflow.observability.event_schema import failure_mode_for
from ai_req_workflow.agents.runtime import AgentRuntime
from ai_req_workflow.mcp_servers.gateway import MCPGateway
from ai_req_workflow.observability.trace_logger import TraceLogger
from ai_req_workflow.providers.factory import create_provider


def parse_args():
    parser = ArgumentParser(description="Run the local requirement-to-code workflow")
    parser.add_argument("--req", help="Requirement file relative to ./requirements")
    parser.add_argument("--root", default=".", help="Project root")
    parser.add_argument("--provider", choices=["demo", "ollama", "gemini"], default="demo")
    parser.add_argument("--target-root", default=None, help="Backend codebase root")
    parser.add_argument("--output-root", default=None, help="Sandbox to write generated code")
    parser.add_argument("--auto", action="store_true", help="Use deterministic human answers")
    parser.add_argument("--resume", help="Resume a run_id from durable checkpoint")
    parser.add_argument(
        "--continue",
        dest="continue_mode",
        action="store_true",
        help="Continue latest saved plan",
    )
    parser.add_argument("--decision", help="Resume decision: approve/retry/reject")
    parser.add_argument("--answers-json", help="Resume clarification answers JSON")
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    root = Path(args.root).resolve()
    plan_store = WorkflowPlanStore(root)
    if args.continue_mode:
        plan = plan_store.latest()
        args.resume = plan.run_id
    if args.resume:
        plan = plan_store.load(args.resume)
        settings = Settings.from_root(
            root,
            provider=plan.provider,
            target_root=Path(plan.target_root),
            output_root=Path(plan.output_root),
        )
        trace = TraceLogger(settings.log_dir, args.resume)
        provider = create_provider(
            plan.provider,
            settings.ollama_url,
            settings.ollama_model,
            settings.gemini_url,
            settings.gemini_model,
        )
        gateway = MCPGateway(
            root,
            target_root=settings.target_root,
            output_root=settings.output_root,
        )
        runtime = AgentRuntime(
            root,
            provider,
            gateway,
            trace,
            target_root=settings.target_root,
            output_root=settings.output_root,
        )
        graph = build_graph(
            runtime,
            settings,
            checkpoint_path=Path(plan.checkpoint_path),
        )
        if args.answers_json:
            answer = json.loads(args.answers_json)
        elif args.decision:
            answer = args.decision.lower()
        elif args.continue_mode:
            interrupt = plan.current_interrupt
            if interrupt and interrupt.get("kind") == "clarification":
                answers = input("Clarification answers JSON: ").strip()
                answer = json.loads(answers)
            elif interrupt:
                answer = input(
                    f"{interrupt.get('kind')} decision "
                    "[approve/retry/reject]: "
                ).strip().lower()
            else:
                raise SystemExit(
                    "Saved plan has no current interrupt; use --resume with decision"
                )
        else:
            raise SystemExit("Resume requires --decision or --answers-json")
        result = resume_graph(graph, args.resume, answer)
        state = get_graph_state(graph, args.resume)
        interrupt = None
        if "__interrupt__" in result:
            interrupt = result["__interrupt__"][0].value
        plan_store.update_state(
            args.resume,
            state["values"],
            interrupt,
            result.get("status", "waiting"),
        )
        plan_store.update_progress(
            args.resume,
            plan.progress + ["resumed from durable checkpoint"],
            result.get("status", "waiting"),
        )
        print(json.dumps({
            "status": result.get("status", "waiting"),
            "run_id": args.resume,
            "trace": str(trace.path),
        }, ensure_ascii=False, indent=2))
        return 0

    if not args.req:
        raise SystemExit("--req is required unless --resume is used")
    target_root = Path(args.target_root).resolve() if args.target_root else None
    output_root = Path(args.output_root).resolve() if args.output_root else None
    settings = Settings.from_root(
        root,
        provider=args.provider,
        target_root=target_root,
        output_root=output_root,
    )
    requirement = (settings.requirements_dir / args.req).resolve()
    try:
        requirement.relative_to(settings.requirements_dir)
    except ValueError:
        raise SystemExit("Requirement path must stay inside ./requirements")
    if not requirement.is_file():
        raise SystemExit(f"Requirement file not found: {requirement}")

    run_id = uuid4().hex[:12]
    trace = TraceLogger(settings.log_dir, run_id)
    trace.record("run_started", run_id=run_id, provider=args.provider)
    gateway = MCPGateway(
        root,
        target_root=settings.target_root,
        output_root=settings.output_root,
    )
    provider = create_provider(
        args.provider,
        settings.ollama_url,
        settings.ollama_model,
        settings.gemini_url,
        settings.gemini_model,
    )
    runtime = AgentRuntime(
        root,
        provider,
        gateway,
        trace,
        target_root=settings.target_root,
        output_root=settings.output_root,
    )
    checkpoint_path = root / ".checkpoints" / f"{run_id}.sqlite"
    graph = build_graph(runtime, settings, checkpoint_path=checkpoint_path)
    initial = {
        "run_id": run_id,
        "requirement_path": requirement.relative_to(root).as_posix(),
        "step_count": 0,
        "token_count": 0,
        "retry_count": 0,
        "started_at": time.monotonic(),
    }
    plan_store.save(
        WorkflowPlan(
            run_id=run_id,
            goal=f"Implement requirement: {args.req}",
            requirement_path=initial["requirement_path"],
            target_root=str(settings.target_root),
            output_root=str(settings.output_root),
            provider=args.provider,
            checkpoint_path=str(checkpoint_path),
            progress=["workflow started"],
            status="waiting",
        )
    )
    try:
        def on_interrupt(payload, result):
            state = get_graph_state(graph, run_id)
            plan_store.update_state(
                run_id,
                state["values"],
                payload,
                "waiting",
            )
            plan_store.update_progress(
                run_id,
                ["workflow started", f"interrupt: {payload['kind']}"],
                "waiting",
            )

        def on_answer(payload, answer):
            decision_name = (
                "clarification_answers"
                if payload["kind"] == "clarification"
                else payload["kind"]
            )
            plan_store.update_decision(
                run_id,
                decision_name,
                answer,
            )

        result = run_graph(
            graph,
            initial,
            run_id,
            auto=args.auto,
            on_interrupt=on_interrupt,
            on_answer=on_answer,
        )
    except Exception as exc:
        trace.record("run_error", error_type=type(exc).__name__, error=str(exc))
        trace.record_failure(
            failure_mode_for(type(exc).__name__, str(exc)),
            type(exc).__name__,
            str(exc),
            phase="cli",
        )
        print(json.dumps({"status": "error", "error": str(exc)}, ensure_ascii=False))
        return 1

    plan_store.update_progress(
        run_id,
        ["workflow started", "run completed"],
        result.get("status", "stopped"),
    )
    plan_store.update_state(
        run_id,
        result,
        None,
        result.get("status", "stopped"),
    )
    trace.record(
        "run_finished",
        status=result.get("status", "stopped"),
        step_count=result.get("step_count", 0),
        token_count=result.get("token_count", 0),
        retry_count=result.get("retry_count", 0),
    )
    print(
        json.dumps(
            {
                "status": result.get("status", "stopped"),
                "run_id": run_id,
                "trace": str(trace.path),
                "written_files": result.get("written_files", []),
                "applied_files": result.get("applied_files", []),
                "review_decision": result.get("review_decision"),
                "evaluation": result.get("evaluation"),
                "review": result.get("review"),
            },
            ensure_ascii=False,
            indent=2,
        )
    )
    return 0 if result.get("status") == "completed" else 2


if __name__ == "__main__":
    raise SystemExit(main())
