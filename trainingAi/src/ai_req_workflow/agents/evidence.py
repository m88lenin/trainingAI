from dataclasses import dataclass


@dataclass(frozen=True)
class Evidence:
    source: str
    line_start: int
    line_end: int
    claim: str
    excerpt: str
    kind: str = "source"

    def to_dict(self) -> dict:
        return {
            "source": self.source,
            "line_start": self.line_start,
            "line_end": self.line_end,
            "claim": self.claim,
            "excerpt": self.excerpt,
            "kind": self.kind,
        }


def source_evidence(
    source: str,
    text: str,
    claim: str,
    needle: str | None = None,
    kind: str = "source",
) -> dict:
    lines = text.splitlines()
    match_index = 0
    if needle:
        lowered = needle.lower()
        for index, line in enumerate(lines):
            if lowered in line.lower():
                match_index = index
                break
    start = max(0, match_index - 1)
    end = min(len(lines), match_index + 2)
    excerpt = "\n".join(lines[start:end]).strip()
    return Evidence(
        source=source,
        line_start=start + 1,
        line_end=end,
        claim=claim,
        excerpt=excerpt or text[:500],
        kind=kind,
    ).to_dict()


def evidence_for_claims(
    source: str,
    text: str,
    claims: list[str],
    kind: str = "source",
) -> list[dict]:
    evidence = []
    for claim in claims:
        words = [word for word in claim.split() if len(word) >= 4]
        needle = next((word for word in words if word.lower() in text.lower()), None)
        evidence.append(source_evidence(source, text, claim, needle, kind))
    return evidence
