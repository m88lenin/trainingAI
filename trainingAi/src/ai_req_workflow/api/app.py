from pathlib import Path
from uuid import uuid4
import time
from urllib.parse import unquote, urlparse
from fastapi import FastAPI, File, Form, HTTPException, UploadFile
from fastapi.responses import RedirectResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel
from ai_req_workflow.agents.runtime import AgentRuntime
from ai_req_workflow.config import Settings
from ai_req_workflow.mcp_servers.gateway import MCPGateway
from ai_req_workflow.observability.trace_logger import TraceLogger
from ai_req_workflow.orchestrator.workflow import (
    build_graph,
    invoke_graph,
    resume_graph,
)
from ai_req_workflow.providers.factory import create_provider
from ai_req_workflow.orchestrator.plan_store import WorkflowPlan, WorkflowPlanStore
from ai_req_workflow.observability.event_schema import failure_mode_for


PROJECT_ROOT = Path(__file__).resolve().parents[3]
DEFAULT_TARGET_ROOT = PROJECT_ROOT / "workspace"
UI_DIR = PROJECT_ROOT / "src" / "ai_req_workflow" / "ui"
app = FastAPI(title="AI Requirement-to-Code Local API", version="1.0")
RUNS: dict[str, dict] = {}
PLAN_STORE = WorkflowPlanStore(PROJECT_ROOT)


def _resolve_source_link(source_link: str) -> Path:
    value = source_link.strip()
    parsed = urlparse(value)
    if parsed.scheme.lower() == "file":
        if parsed.netloc:
            path_text = f"//{parsed.netloc}{unquote(parsed.path)}"
        else:
            path_text = unquote(parsed.path)
            if (
                len(path_text) >= 3
                and path_text[0] == "/"
                and path_text[2] == ":"
            ):
                path_text = path_text[1:]
        return Path(path_text).resolve()
    return Path(value).resolve()


class ResumeRequest(BaseModel):
    decision: str | None = None
    answers: dict | None = None
    gemini_api_key: str | None = None


def _interrupt_payload(result: dict) -> dict | None:
    interrupts = result.get("__interrupt__")
    if not interrupts:
        return None
    return interrupts[0].value


def _workflow_response(run_id: str, result: dict, target_root: Path) -> dict:
    interrupt = _interrupt_payload(result)
    if interrupt:
        return {
            "run_id": run_id,
            "status": "waiting_for_user",
            "target_root": str(target_root),
            "interrupt": interrupt,
        }
    return {
        "run_id": run_id,
        "status": result.get("status", "stopped"),
        "target_root": str(target_root),
        "written_files": result.get("written_files", []),
        "applied_files": result.get("applied_files", []),
        "evaluation": result.get("evaluation"),
        "review": result.get("review"),
    }


@app.get("/health")
def health() -> dict:
    return {"status": "ok"}


@app.get("/", include_in_schema=False)
def ui_root() -> RedirectResponse:
    return RedirectResponse(url="/ui/")


@app.post("/api/workflows")
def create_workflow(
    requirement: UploadFile = File(...),
    target_root: str | None = Form(default=None),
    source_link: str | None = Form(default=None),
    provider_name: str = Form(default="demo"),
    gemini_api_key: str | None = Form(default=None),
) -> dict:
    if provider_name not in {"demo", "ollama", "gemini"}:
        raise HTTPException(status_code=400, detail="Unknown provider")
    run_id = uuid4().hex[:12]
    backend_source = source_link or target_root
    backend_root = (
        _resolve_source_link(backend_source)
        if backend_source
        else DEFAULT_TARGET_ROOT
    )
    if not backend_root.is_dir():
        raise HTTPException(
            status_code=400,
            detail=f"Backend target root does not exist: {backend_root}",
        )

    try:
        requirement_text = requirement.file.read().decode("utf-8")
    except UnicodeDecodeError as exc:
        raise HTTPException(status_code=400, detail="Requirement file must be UTF-8") from exc

    staging_root = PROJECT_ROOT / ".staging" / run_id
    settings = Settings.from_root(
        PROJECT_ROOT,
        provider=provider_name,
        target_root=backend_root,
        output_root=staging_root,
    )
    try:
        provider = create_provider(
            provider_name,
            settings.ollama_url,
            settings.ollama_model,
            settings.gemini_url,
            settings.gemini_model,
            gemini_api_key,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    staging_root.mkdir(parents=True, exist_ok=True)
    settings.requirements_dir.mkdir(parents=True, exist_ok=True)
    requirement_path = settings.requirements_dir / f"api_{run_id}.md"
    requirement_path.write_text(requirement_text, encoding="utf-8")

    trace = TraceLogger(settings.log_dir, run_id)
    trace.record("run_started", run_id=run_id, provider=provider_name, api=True)
    gateway = MCPGateway(
        PROJECT_ROOT,
        target_root=settings.target_root,
        output_root=settings.output_root,
    )
    runtime = AgentRuntime(
        PROJECT_ROOT,
        provider,
        gateway,
        trace,
        target_root=settings.target_root,
        output_root=settings.output_root,
    )
    initial = {
        "run_id": run_id,
        "requirement_path": requirement_path.relative_to(PROJECT_ROOT).as_posix(),
        "step_count": 0,
        "token_count": 0,
        "retry_count": 0,
        "started_at": time.monotonic(),
    }

    checkpoint_path = PROJECT_ROOT / ".checkpoints" / f"{run_id}.sqlite"
    graph = build_graph(runtime, settings, checkpoint_path=checkpoint_path)
    PLAN_STORE.save(
        WorkflowPlan(
            run_id=run_id,
            goal="Implement uploaded requirement",
            requirement_path=requirement_path.relative_to(PROJECT_ROOT).as_posix(),
            target_root=str(backend_root),
            output_root=str(staging_root),
            provider=provider_name,
            checkpoint_path=str(checkpoint_path),
            progress=["workflow started"],
            status="waiting",
        )
    )
    try:
        result = invoke_graph(graph, initial, run_id)
    except Exception as exc:
        trace.record("run_error", error_type=type(exc).__name__, error=str(exc))
        trace.record_failure(
            failure_mode_for(type(exc).__name__, str(exc)),
            type(exc).__name__,
            str(exc),
            phase="api_create",
        )
        raise HTTPException(status_code=500, detail=str(exc)) from exc

    RUNS[run_id] = {
        "graph": graph,
        "trace": trace,
        "target_root": backend_root,
        "last_result": result,
    }
    interrupt = _interrupt_payload(result)
    PLAN_STORE.update_state(
        run_id,
        result,
        interrupt,
        result.get("status", "waiting"),
    )

    if not _interrupt_payload(result):
        trace.record(
            "run_finished",
            status=result.get("status", "stopped"),
            step_count=result.get("step_count", 0),
            token_count=result.get("token_count", 0),
            retry_count=result.get("retry_count", 0),
        )
    response = _workflow_response(run_id, result, backend_root)
    response["trace"] = str(trace.path)
    return response


@app.post("/api/workflows/{run_id}/resume")
def resume_workflow(run_id: str, request: ResumeRequest) -> dict:
    entry = RUNS.get(run_id)
    if not entry:
        try:
            plan = PLAN_STORE.load(run_id)
            settings = Settings.from_root(
                PROJECT_ROOT,
                provider=plan.provider,
                target_root=Path(plan.target_root),
                output_root=Path(plan.output_root),
            )
            provider = create_provider(
                plan.provider,
                settings.ollama_url,
                settings.ollama_model,
                settings.gemini_url,
                settings.gemini_model,
                request.gemini_api_key,
            )
            gateway = MCPGateway(
                PROJECT_ROOT,
                target_root=settings.target_root,
                output_root=settings.output_root,
            )
            trace = TraceLogger(settings.log_dir, run_id)
            runtime = AgentRuntime(
                PROJECT_ROOT,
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
            entry = {
                "graph": graph,
                "trace": trace,
                "target_root": Path(plan.target_root),
                "last_result": {},
            }
            RUNS[run_id] = entry
        except FileNotFoundError as exc:
            raise HTTPException(
                status_code=404,
                detail="Workflow run or durable plan not found",
            ) from exc
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    try:
        interrupt = _interrupt_payload(entry["last_result"])
        kind = interrupt["kind"] if interrupt else (
            "clarification" if request.answers is not None else "review"
        )
        if kind == "clarification":
            if request.answers is None:
                raise HTTPException(status_code=400, detail="answers is required")
            answer = request.answers
        else:
            if request.decision is None:
                raise HTTPException(status_code=400, detail="decision is required")
            answer = request.decision.lower()

        result = resume_graph(entry["graph"], run_id, answer)
        entry["last_result"] = result
        plan = PLAN_STORE.load(run_id)
        decision_name = (
            "clarification_answers"
            if kind == "clarification"
            else kind
        )
        decision_value = request.answers if kind == "clarification" else request.decision
        PLAN_STORE.update_decision(
            run_id,
            decision_name,
            decision_value,
        )
        PLAN_STORE.update_state(
            run_id,
            result,
            _interrupt_payload(result),
            result.get("status", "waiting"),
        )
    except HTTPException:
        raise
    except Exception as exc:
        entry["trace"].record("run_error", error_type=type(exc).__name__, error=str(exc))
        entry["trace"].record_failure(
            failure_mode_for(type(exc).__name__, str(exc)),
            type(exc).__name__,
            str(exc),
            phase="api_resume",
        )
        raise HTTPException(status_code=500, detail=str(exc)) from exc

    entry["trace"].record(
        "run_resumed",
        run_id=run_id,
        interrupt_kind=kind,
        decision=request.decision,
    )
    if not _interrupt_payload(result):
        entry["trace"].record(
            "run_finished",
            status=result.get("status", "stopped"),
            step_count=result.get("step_count", 0),
            token_count=result.get("token_count", 0),
            retry_count=result.get("retry_count", 0),
        )
    response = _workflow_response(run_id, result, entry["target_root"])
    response["trace"] = str(entry["trace"].path)
    return response


app.mount("/ui", StaticFiles(directory=UI_DIR, html=True), name="ui")
