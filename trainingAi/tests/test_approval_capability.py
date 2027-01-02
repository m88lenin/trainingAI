from pathlib import Path
import pytest
from ai_req_workflow.guardrails.approval import ApprovalCapabilityStore


def test_approval_capability_is_one_time_and_file_bound(tmp_path: Path):
    store = ApprovalCapabilityStore(tmp_path)
    capability = store.issue(
        "run-001",
        {"solution.py": "print('ok')"},
    )
    store.validate(
        capability.token,
        "solution.py",
        "print('ok')",
    )
    store.consume(
        "run-001",
        capability.token,
        {"solution.py": "print('ok')"},
    )
    with pytest.raises(PermissionError, match="already consumed"):
        store.validate(
            capability.token,
            "solution.py",
            "print('ok')",
        )

    capability2 = store.issue(
        "run-002",
        {"solution.py": "print('ok')"},
    )
    with pytest.raises(PermissionError, match="file changed"):
        store.validate(
            capability2.token,
            "solution.py",
            "print('changed')",
        )
