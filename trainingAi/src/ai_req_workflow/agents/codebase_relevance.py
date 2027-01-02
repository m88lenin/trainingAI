from dataclasses import dataclass
import re
from typing import Any


@dataclass(frozen=True)
class RankedCodebaseItem:
    path: str
    text: str
    score: float


def _tokens(text: str) -> set[str]:
    return {
        token
        for token in re.findall(r"[a-zA-Z_][a-zA-Z0-9_]{2,}", text.lower())
    }


def _score(query_tokens: set[str], text: str, path: str) -> float:
    text_tokens = _tokens(text)
    path_tokens = _tokens(path)
    overlap = len(query_tokens & (text_tokens | path_tokens))
    path_overlap = len(query_tokens & path_tokens)
    return float(overlap + path_overlap * 2)


def rank_codebase_items(
    contents: list[dict],
    query: str,
    *,
    max_files: int = 8,
) -> list[RankedCodebaseItem]:
    query_tokens = _tokens(query)
    ranked = [
        RankedCodebaseItem(
            path=item.get("path", ""),
            text=item.get("text", ""),
            score=_score(query_tokens, item.get("text", ""), item.get("path", "")),
        )
        for item in contents
    ]
    ranked.sort(key=lambda item: item.score, reverse=True)
    return ranked[:max_files]


def extract_relevant_segments(
    text: str,
    query: str,
    *,
    max_chars: int = 4000,
) -> str:
    if len(text) <= max_chars:
        return text
    query_tokens = _tokens(query)
    lines = text.splitlines()
    scored_lines = []
    for index, line in enumerate(lines):
        score = len(query_tokens & _tokens(line))
        scored_lines.append((score, index, line))
    scored_lines.sort(key=lambda item: (item[0], -item[1]), reverse=True)

    selected_indexes = set()
    for score, index, _ in scored_lines:
        if score <= 0:
            continue
        selected_indexes.update(range(max(0, index - 3), min(len(lines), index + 4)))
        if sum(len(lines[i]) + 1 for i in selected_indexes) >= max_chars:
            break

    if not selected_indexes:
        selected_indexes.update(range(0, min(len(lines), 40)))

    selected = [
        line
        for index, line in enumerate(lines)
        if index in selected_indexes
    ]
    result = "\n".join(selected)
    if len(result) > max_chars:
        result = result[:max_chars]
    if len(result) < len(text):
        result += "\n...[RELEVANT SEGMENTS]"
    return result


def relevant_codebase_context(
    contents: list[dict],
    query: str,
    *,
    max_files: int = 8,
    max_chars_per_file: int = 4000,
) -> tuple[list[dict], dict]:
    ranked = rank_codebase_items(contents, query, max_files=max_files)
    kept = []
    removed = []
    for item in ranked:
        original = next(
            (content for content in contents if content.get("path") == item.path),
            None,
        )
        if original is None:
            continue
        text = extract_relevant_segments(
            item.text,
            query,
            max_chars=max_chars_per_file,
        )
        kept.append({
            **original,
            "text": text,
            "relevance_score": item.score,
        })
        if len(item.text) > max_chars_per_file:
            removed.append(f"relevant_segments:{item.path}")
    if len(contents) > max_files:
        removed.append("lower_relevance_files")
    return kept, {
        "ranked_files": [item.path for item in ranked],
        "removed_items": removed,
    }
