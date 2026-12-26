from pathlib import Path
from fastmcp import FastMCP


mcp = FastMCP("filesystem-read-mcp")
_allowed_roots: tuple[Path, ...] = ()
_root = Path.cwd()


def configure(allowed_roots: tuple[Path, ...], root: Path | None = None) -> None:
    global _allowed_roots, _root
    _allowed_roots = tuple(path.resolve() for path in allowed_roots)
    _root = (root or Path.cwd()).resolve()


def _safe_path(relative_path: str) -> Path:
    candidate = (_root / relative_path).resolve()
    if not any(candidate == root or root in candidate.parents for root in _allowed_roots):
        raise PermissionError(f"Path outside read whitelist: {relative_path}")
    return candidate


def _display_path(path: Path) -> str:
    try:
        return path.relative_to(_root).as_posix()
    except ValueError:
        return path.as_posix()


def _read_text(relative_path: str) -> dict:
    """Read a UTF-8 text file inside the configured read-only whitelist."""
    path = _safe_path(relative_path)
    if not path.is_file():
        raise FileNotFoundError(str(path))
    return {"path": _display_path(path), "text": path.read_text(encoding="utf-8")}


mcp.tool(_read_text, name="read_text")


def read_text(relative_path: str) -> dict:
    return _read_text(relative_path)


def _list_files(relative_dir: str, extensions: list[str] | None = None) -> list[str]:
    """List files in an allowed directory, optionally filtered by suffix."""
    directory = _safe_path(relative_dir)
    if not directory.is_dir():
        raise NotADirectoryError(str(directory))
    allowed = set(extensions or [])
    paths = [
        path for path in directory.rglob("*")
        if path.is_file() and (not allowed or path.suffix.lower() in allowed)
    ]
    return [_display_path(path) for path in paths]


mcp.tool(_list_files, name="list_files")


def list_files(relative_dir: str, extensions: list[str] | None = None) -> list[str]:
    return _list_files(relative_dir, extensions)


def main() -> None:
    configure(
        (Path.cwd() / "requirements", Path.cwd() / "workspace"),
        root=Path.cwd(),
    )
    mcp.run(transport="stdio")


if __name__ == "__main__":
    main()

