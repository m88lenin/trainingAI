from argparse import ArgumentParser
from pathlib import Path
import json
import time
from uuid import uuid4
from ai_req_workflow.config import Settings
from ai_req_workflow.orchestrator.workflow import build_graph, run_graph
from ai_req_workflow.agents.runtime import AgentRuntime
from ai_req_workflow.mcp_servers.gateway import MCPGateway
from ai_req_workflow.observability.trace_logger import TraceLogger
from ai_req_workflow.providers.factory import create_provider


def parse_args():
    parser = ArgumentParser(description="Run the local requirement-to-code workflow")
    parser.add_argument("--req", required=True, help="Requirement file relative to ./requirements")
    parser.add_argument("--root", default=".", help="Project root")
    parser.add_argument("--provider", choices=["demo", "ollama", "gemini"], default="demo")
    parser.add_argument("--target-root", default=None, help="Backend codebase root")
    parser.add_argument("--output-root", default=None, help="Sandbox to write generated code")
    parser.add_argument("--auto", action="store_true", help="Use deterministic human answers")
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    root = Path(args.root).resolve()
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
    graph = build_graph(runtime, settings)
    initial = {
        "requirement_path": requirement.relative_to(root).as_posix(),
        "step_count": 0,
        "token_count": 0,
        "retry_count": 0,
        "started_at": time.monotonic(),
    }
    try:
        result = run_graph(graph, initial, run_id, auto=args.auto)
    except Exception as exc:
        trace.record("run_error", error_type=type(exc).__name__, error=str(exc))
        print(json.dumps({"status": "error", "error": str(exc)}, ensure_ascii=False))
        return 1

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
