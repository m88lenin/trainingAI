from pathlib import Path
from ai_req_workflow.orchestrator.plan_store import (
    WorkflowPlan,
    WorkflowPlanStore,
)


def test_plan_store_persists_goal_progress_and_resume_metadata(tmp_path: Path):
    store = WorkflowPlanStore(tmp_path)
    plan = WorkflowPlan(
        run_id="run-001",
        goal="Implement requirement",
        requirement_path="requirements/sample_req.md",
        target_root=str(tmp_path / "backend"),
        output_root=str(tmp_path / "staging"),
        provider="demo",
        checkpoint_path=str(tmp_path / "workflow.sqlite"),
        progress=["workflow started"],
        status="waiting",
    )
    path = store.save(plan)
    assert path.is_file()
    loaded = store.load("run-001")
    assert loaded.goal == "Implement requirement"
    assert loaded.checkpoint_path == plan.checkpoint_path

    store.update_progress(
        "run-001",
        ["workflow started", "resumed from durable checkpoint"],
        "waiting",
    )
    updated = store.load("run-001")
    assert updated.progress[-1] == "resumed from durable checkpoint"


def test_plan_store_latest_returns_most_recent_plan(tmp_path: Path):
    store = WorkflowPlanStore(tmp_path)
    for run_id in ("older", "newer"):
        store.save(
            WorkflowPlan(
                run_id=run_id,
                goal=run_id,
                requirement_path="requirements/sample_req.md",
                target_root=str(tmp_path / "backend"),
                output_root=str(tmp_path / "staging"),
                provider="demo",
                checkpoint_path=str(tmp_path / f"{run_id}.sqlite"),
                progress=["workflow started"],
                status="waiting",
            )
        )
    assert store.latest().run_id == "newer"
