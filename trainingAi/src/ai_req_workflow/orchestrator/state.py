from operator import add
from typing import Annotated, TypedDict


class WorkflowState(TypedDict, total=False):
    run_id: str
    requirement_path: str
    requirement_analysis: dict
    codebase_analysis: dict
    reconciled: dict
    clarification_answers: dict
    proposal: dict
    evaluation: dict
    generated_files: dict
    generated_evidence: list[dict]
    change_rationale: dict
    written_files: list[str]
    applied_files: list[str]
    review: dict
    review_evidence: list[dict]
    status: str
    step_count: Annotated[int, add]
    token_count: Annotated[int, add]
    retry_count: int
    started_at: float
    review_decision: str
