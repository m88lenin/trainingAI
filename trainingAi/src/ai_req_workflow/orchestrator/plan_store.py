from dataclasses import dataclass, fields, is_dataclass
from pathlib import Path
import json


@dataclass(frozen=True)
class WorkflowPlan:
    run_id: str
    goal: str
    requirement_path: str
    target_root: str
    output_root: str
    provider: str
    checkpoint_path: str
    progress: list[str]
    status: str = "waiting"
    current_state: dict | None = None
    current_interrupt: dict | None = None
    important_decisions: dict | None = None


class WorkflowPlanStore:
    def __init__(self, root: Path):
        self.root = root.resolve()
        self.directory = self.root / ".checkpoints"
        self.directory.mkdir(parents=True, exist_ok=True)

    def path(self, run_id: str) -> Path:
        return self.directory / f"{run_id}.json"

    def save(self, plan: WorkflowPlan) -> Path:
        path = self.path(plan.run_id)
        path.write_text(
            json.dumps(
                {
                    "run_id": plan.run_id,
                    "goal": plan.goal,
                    "requirement_path": plan.requirement_path,
                    "target_root": plan.target_root,
                    "output_root": plan.output_root,
                    "provider": plan.provider,
                    "checkpoint_path": plan.checkpoint_path,
                    "progress": plan.progress,
                    "status": plan.status,
                    "current_state": _json_safe(plan.current_state or {}),
                    "current_interrupt": _json_safe(plan.current_interrupt),
                    "important_decisions": _json_safe(
                        plan.important_decisions or {}
                    ),
                },
                ensure_ascii=False,
                indent=2,
            ),
            encoding="utf-8",
        )
        return path

    def load(self, run_id: str) -> WorkflowPlan:
        path = self.path(run_id)
        if not path.is_file():
            raise FileNotFoundError(f"Workflow plan not found: {path}")
        data = json.loads(path.read_text(encoding="utf-8"))
        return WorkflowPlan(
            run_id=data["run_id"],
            goal=data["goal"],
            requirement_path=data["requirement_path"],
            target_root=data["target_root"],
            output_root=data["output_root"],
            provider=data["provider"],
            checkpoint_path=data["checkpoint_path"],
            progress=data.get("progress", []),
            status=data.get("status", "waiting"),
            current_state=data.get("current_state", {}),
            current_interrupt=data.get("current_interrupt"),
            important_decisions=data.get("important_decisions", {}),
        )

    def latest(self) -> WorkflowPlan:
        paths = sorted(
            self.directory.glob("*.json"),
            key=lambda path: path.stat().st_mtime,
            reverse=True,
        )
        if not paths:
            raise FileNotFoundError("No workflow plan found")
        return self.load(paths[0].stem)

    def update_progress(
        self,
        run_id: str,
        progress: list[str],
        status: str,
    ) -> None:
        plan = self.load(run_id)
        self.save(
            WorkflowPlan(
                run_id=plan.run_id,
                goal=plan.goal,
                requirement_path=plan.requirement_path,
                target_root=plan.target_root,
                output_root=plan.output_root,
                provider=plan.provider,
                checkpoint_path=plan.checkpoint_path,
                progress=progress,
                status=status,
                current_state=plan.current_state,
                current_interrupt=plan.current_interrupt,
                important_decisions=plan.important_decisions,
            )
        )

    def update_state(
        self,
        run_id: str,
        current_state: dict,
        current_interrupt: dict | None,
        status: str,
    ) -> None:
        plan = self.load(run_id)
        safe_state = dict(current_state)
        safe_state.pop("__interrupt__", None)
        self.save(
            WorkflowPlan(
                run_id=plan.run_id,
                goal=plan.goal,
                requirement_path=plan.requirement_path,
                target_root=plan.target_root,
                output_root=plan.output_root,
                provider=plan.provider,
                checkpoint_path=plan.checkpoint_path,
                progress=plan.progress,
                status=status,
                current_state=_json_safe(safe_state),
                current_interrupt=_json_safe(current_interrupt),
                important_decisions=plan.important_decisions,
            )
        )

    def update_decision(
        self,
        run_id: str,
        decision_name: str,
        decision_value,
    ) -> None:
        plan = self.load(run_id)
        decisions = dict(plan.important_decisions or {})
        decisions[decision_name] = decision_value
        self.save(
            WorkflowPlan(
                run_id=plan.run_id,
                goal=plan.goal,
                requirement_path=plan.requirement_path,
                target_root=plan.target_root,
                output_root=plan.output_root,
                provider=plan.provider,
                checkpoint_path=plan.checkpoint_path,
                progress=plan.progress,
                status=plan.status,
                current_state=plan.current_state,
                current_interrupt=plan.current_interrupt,
                important_decisions=decisions,
            )
        )


def _json_safe(value):
    if is_dataclass(value) and not isinstance(value, type):
        return {
            field.name: _json_safe(getattr(value, field.name))
            for field in fields(value)
        }
    if isinstance(value, dict):
        return {key: _json_safe(item) for key, item in value.items()}
    if isinstance(value, (list, tuple)):
        return [_json_safe(item) for item in value]
    if isinstance(value, (str, int, float, bool)) or value is None:
        return value
    return str(value)
