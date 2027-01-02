from pathlib import Path
from ai_req_workflow.agents.runtime import AgentRuntime
from ai_req_workflow.config import Settings
from ai_req_workflow.orchestrator.workflow import build_graph, run_graph
from ai_req_workflow.mcp_servers.gateway import MCPGateway
from ai_req_workflow.observability.trace_logger import TraceLogger
from ai_req_workflow.providers.demo import DemoProvider
from ai_req_workflow.orchestrator.workflow import invoke_graph, resume_graph


def test_full_demo_workflow(tmp_path: Path):
    root = Path(__file__).resolve().parents[1]
    settings = Settings.from_root(root, provider="demo")
    trace = TraceLogger(tmp_path, "test")
    runtime = AgentRuntime(root, DemoProvider(), MCPGateway(root), trace)
    graph = build_graph(runtime, settings)
    result = run_graph(
        graph,
        {
            "run_id": "test-run",
            "requirement_path": "requirements/sample_req.md",
            "step_count": 0,
            "token_count": 0,
            "retry_count": 0,
            "started_at": 0.0,
        },
        "test-thread",
        auto=True,
    )
    assert result["status"] == "completed"
    assert result["review_decision"] == "approve"
    assert result["review"]["passed"]
    assert result["requirement_analysis"]["acceptance_criteria"]
    assert result["written_files"]
    assert result["applied_files"]


def test_durable_checkpoint_resumes_after_new_graph(tmp_path: Path):
    root = Path(__file__).resolve().parents[1]
    settings = Settings.from_root(root, provider="demo")
    checkpoint_path = tmp_path / "workflow.sqlite"
    initial = {
        "run_id": "durable-thread",
        "requirement_path": "requirements/sample_req.md",
        "step_count": 0,
        "token_count": 0,
        "retry_count": 0,
        "started_at": 0.0,
    }

    trace1 = TraceLogger(tmp_path, "first")
    runtime1 = AgentRuntime(root, DemoProvider(), MCPGateway(root), trace1)
    graph1 = build_graph(runtime1, settings, checkpoint_path=checkpoint_path)
    first = invoke_graph(graph1, initial, "durable-thread")
    assert first["__interrupt__"][0].value["kind"] == "requirement_review"

    trace2 = TraceLogger(tmp_path, "second")
    runtime2 = AgentRuntime(root, DemoProvider(), MCPGateway(root), trace2)
    graph2 = build_graph(runtime2, settings, checkpoint_path=checkpoint_path)
    resumed = resume_graph(graph2, "durable-thread", "approve")
    assert resumed["__interrupt__"][0].value["kind"] == "clarification"

