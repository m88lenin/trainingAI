from ai_req_workflow.agents.evidence import evidence_for_claims, source_evidence


def test_evidence_has_source_line_and_excerpt():
    evidence = source_evidence(
        "requirements/brd.md",
        "Title\nThe API must return 200.\nMore detail",
        "API success response",
        "return 200",
        kind="requirement",
    )
    assert evidence["source"] == "requirements/brd.md"
    assert evidence["line_start"] == 1
    assert evidence["line_end"] == 3
    assert "return 200" in evidence["excerpt"]
    assert evidence["kind"] == "requirement"


def test_evidence_for_claims_returns_one_item_per_claim():
    evidence = evidence_for_claims(
        "knowledge/rules.md",
        "Use pytest.\nKeep endpoints small.",
        ["Use pytest", "Keep endpoints small"],
        kind="rag",
    )
    assert len(evidence) == 2
    assert all(item["source"] == "knowledge/rules.md" for item in evidence)
