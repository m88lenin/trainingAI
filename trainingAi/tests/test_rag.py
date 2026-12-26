from pathlib import Path
from ai_req_workflow.rag.local_rag import LocalRAG


def test_rag_cites_local_source(tmp_path: Path):
    knowledge = tmp_path / "knowledge"
    knowledge.mkdir()
    (knowledge / "rules.md").write_text(
        "Python functions must use type hints.",
        encoding="utf-8",
    )
    rag = LocalRAG(knowledge, tmp_path / ".chroma")
    hits = rag.retrieve("Python type hints", top_k=1, min_score=0.0)
    assert hits
    assert hits[0].source == "rules.md"


def test_rag_abstains_when_no_evidence(tmp_path: Path):
    knowledge = tmp_path / "knowledge"
    knowledge.mkdir()
    (knowledge / "rules.md").write_text("Use pytest.", encoding="utf-8")
    rag = LocalRAG(knowledge, tmp_path / ".chroma")
    assert rag.retrieve("quantum banana", min_score=0.99) == []

