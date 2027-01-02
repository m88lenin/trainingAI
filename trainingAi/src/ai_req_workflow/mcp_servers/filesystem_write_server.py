from pathlib import Path
from fastmcp import FastMCP
from ai_req_workflow.guardrails.approval import ApprovalCapabilityStore


mcp = FastMCP("filesystem-write-mcp")
_sandbox = Path.cwd() / "output_code"
_target_root = Path.cwd() / "output_code"
_root = Path.cwd()


def configure(
    sandbox: Path,
    root: Path | None = None,
    target_root: Path | None = None,
) -> None:
    global _sandbox, _target_root, _root
    _sandbox = sandbox.resolve()
    _target_root = (target_root or sandbox).resolve()
    _root = (root or Path.cwd()).resolve()


def _safe_path(relative_path: str) -> Path:
    candidate = (_sandbox / relative_path).resolve()
    if candidate != _sandbox and _sandbox not in candidate.parents:
        raise PermissionError(f"Path outside write sandbox: {relative_path}")
    return candidate


def _safe_target_path(relative_path: str) -> Path:
    candidate = (_target_root / relative_path).resolve()
    if candidate != _target_root and _target_root not in candidate.parents:
        raise PermissionError(f"Path outside target root: {relative_path}")
    return candidate


def _display_path(path: Path) -> str:
    try:
        return path.relative_to(_root).as_posix()
    except ValueError:
        return path.as_posix()


def _write_text(relative_path: str, text: str) -> dict:
    """Write UTF-8 text only inside the output_code sandbox."""
    path = _safe_path(relative_path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")
    return {"path": _display_path(path), "bytes": len(text.encode("utf-8"))}


mcp.tool(_write_text, name="write_text")


def write_text(relative_path: str, text: str) -> dict:
    return _write_text(relative_path, text)


def _apply_text(
    relative_path: str,
    text: str,
    approval_token: str,
) -> dict:
    """Apply approved text only into the configured backend target root."""
    ApprovalCapabilityStore(_root).validate(
        approval_token,
        relative_path,
        text,
    )
    path = _safe_target_path(relative_path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")
    return {"path": _display_path(path), "bytes": len(text.encode("utf-8"))}


mcp.tool(_apply_text, name="apply_text")


def apply_text(
    relative_path: str,
    text: str,
    approval_token: str,
) -> dict:
    return _apply_text(relative_path, text, approval_token)


def main() -> None:
    configure(Path.cwd() / "output_code", root=Path.cwd())
    mcp.run(transport="stdio")


if __name__ == "__main__":
    main()

