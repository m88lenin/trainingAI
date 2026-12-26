from pathlib import Path
from fastmcp import FastMCP
from ai_req_workflow.rag.local_rag import LocalRAG


mcp = FastMCP("docs-rag-mcp")
_rag: LocalRAG | None = None


def configure(knowledge_dir: Path, chroma_dir: Path) -> None:
    global _rag
    _rag = LocalRAG(knowledge_dir, chroma_dir)


def _search_knowledge_base(query: str, top_k: int = 3) -> list[dict]:
    """Read-only knowledge retrieval. Returns source metadata for citation."""
    if _rag is None:
        raise RuntimeError("docs-rag-mcp is not configured")
    if not query.strip() or top_k < 1 or top_k > 10:
        raise ValueError("query must be non-empty and top_k must be 1..10")
    return [
        {"source": item.source, "text": item.text, "score": item.score}
        for item in _rag.retrieve(query, top_k=top_k)
    ]


mcp.tool(_search_knowledge_base, name="search_knowledge_base")


def search_knowledge_base(query: str, top_k: int = 3) -> list[dict]:
    return _search_knowledge_base(query, top_k)


def main() -> None:
    configure(Path.cwd() / "knowledge_base", Path.cwd() / ".chroma")
    mcp.run(transport="stdio")


if __name__ == "__main__":
    main()

