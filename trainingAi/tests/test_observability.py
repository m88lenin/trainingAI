from ai_req_workflow.observability.event_schema import (
    FAILURE_MODES,
    failure_mode_for,
)


def test_failure_mode_taxonomy_covers_hard_guards():
    assert "approval_missing" in FAILURE_MODES
    assert "permission_denied" in FAILURE_MODES
    assert "path_escape" in FAILURE_MODES
    assert failure_mode_for("PermissionError", "Path outside") == "permission_denied"
    assert failure_mode_for("PermissionError", "approval capability missing") == "approval_missing"
    assert failure_mode_for("ValueError", "missing required fields") == "schema_error"
