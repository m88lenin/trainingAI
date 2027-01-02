from pathlib import Path
import pytest
from ai_req_workflow.mcp_servers.gateway import MCPGateway
from ai_req_workflow.guardrails.approval import ApprovalCapabilityStore
from ai_req_workflow.mcp_servers import docs_rag_server


def test_read_and_write_permissions(tmp_path: Path):
    (tmp_path / "requirements").mkdir()
    (tmp_path / "workspace").mkdir()
    (tmp_path / "knowledge_base").mkdir()
    (tmp_path / "requirements" / "req.md").write_text("hello", encoding="utf-8")
    gateway = MCPGateway(tmp_path)
    assert gateway.read_text("requirements/req.md")["text"] == "hello"
    gateway.write_text("solution.py", "print('ok')")
    assert (tmp_path / "output_code" / "solution.py").exists()


def test_write_cannot_escape_sandbox(tmp_path: Path):
    (tmp_path / "requirements").mkdir()
    (tmp_path / "workspace").mkdir()
    (tmp_path / "knowledge_base").mkdir()
    gateway = MCPGateway(tmp_path)
    with pytest.raises(PermissionError):
        gateway.write_text("../outside.py", "bad")


def test_read_cannot_escape_whitelist(tmp_path: Path):
    (tmp_path / "requirements").mkdir()
    (tmp_path / "workspace").mkdir()
    (tmp_path / "knowledge_base").mkdir()
    (tmp_path / "outside.txt").write_text("secret", encoding="utf-8")
    gateway = MCPGateway(tmp_path)
    with pytest.raises(PermissionError):
        gateway.read_text("outside.txt")


def test_apply_requires_approved_target_root(tmp_path: Path):
    (tmp_path / "requirements").mkdir()
    (tmp_path / "backend").mkdir()
    (tmp_path / "knowledge_base").mkdir()
    (tmp_path / "staging").mkdir()
    gateway = MCPGateway(
        tmp_path,
        target_root=tmp_path / "backend",
        output_root=tmp_path / "staging",
    )
    gateway.write_text("solution.py", "staged")
    assert (tmp_path / "staging" / "solution.py").read_text() == "staged"
    assert not (tmp_path / "backend" / "solution.py").exists()

    capability = ApprovalCapabilityStore(tmp_path).issue(
        "run-001",
        {"solution.py": "approved"},
    )
    gateway.apply_text(
        "solution.py",
        "approved",
        approval_token=capability.token,
    )
    assert (tmp_path / "backend" / "solution.py").read_text() == "approved"

    with pytest.raises(PermissionError):
        gateway.apply_text(
            "../outside.py",
            "bad",
            approval_token=capability.token,
        )


def test_apply_requires_approval_capability(tmp_path: Path):
    (tmp_path / "requirements").mkdir()
    (tmp_path / "backend").mkdir()
    (tmp_path / "knowledge_base").mkdir()
    (tmp_path / "staging").mkdir()
    gateway = MCPGateway(
        tmp_path,
        target_root=tmp_path / "backend",
        output_root=tmp_path / "staging",
    )
    with pytest.raises(PermissionError, match="approval capability"):
        gateway.apply_text("solution.py", "approved")


def test_mcp_permission_manifest_reports_actual_roots(tmp_path: Path):
    (tmp_path / "requirements").mkdir()
    (tmp_path / "backend").mkdir()
    (tmp_path / "knowledge_base").mkdir()
    (tmp_path / "staging").mkdir()
    gateway = MCPGateway(
        tmp_path,
        target_root=tmp_path / "backend",
        output_root=tmp_path / "staging",
    )
    permissions = gateway.permissions()

    assert str(tmp_path / "requirements") in permissions["read_roots"]
    assert permissions["staging_sandbox"] == str(tmp_path / "staging")
    assert permissions["approved_target_root"] == str(tmp_path / "backend")


def test_mcp_gateway_validates_arguments_before_call(tmp_path: Path):
    (tmp_path / "requirements").mkdir()
    (tmp_path / "workspace").mkdir()
    (tmp_path / "knowledge_base").mkdir()
    gateway = MCPGateway(tmp_path)

    with pytest.raises(ValueError, match="at least"):
        gateway.read_text("")


def test_mcp_gateway_rejects_unknown_or_wrong_server_tool(tmp_path: Path):
    (tmp_path / "requirements").mkdir()
    (tmp_path / "workspace").mkdir()
    (tmp_path / "knowledge_base").mkdir()
    gateway = MCPGateway(tmp_path)

    with pytest.raises(ValueError, match="Unknown MCP tool"):
        gateway._call(
            docs_rag_server.mcp,
            "unknown_tool",
            {},
        )

    with pytest.raises(ValueError, match="belongs to"):
        gateway._call(
            docs_rag_server.mcp,
            "write_text",
            {"relative_path": "solution.py", "text": "bad"},
        )

