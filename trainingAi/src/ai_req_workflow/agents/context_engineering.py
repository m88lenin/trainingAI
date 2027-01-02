from dataclasses import dataclass
from typing import Any
import json
import math


@dataclass(frozen=True)
class ContextPruneResult:
    data: dict
    before_tokens: int
    after_tokens: int
    removed_items: tuple[str, ...]


def estimate_tokens(value: Any) -> int:
    text = value if isinstance(value, str) else json.dumps(
        value,
        ensure_ascii=False,
        sort_keys=True,
    )
    return max(1, len(text.split()), math.ceil(len(text) / 4))


def prune_context(
    data: dict,
    *,
    keep_latest_tool_result: bool = True,
    max_context_tokens: int = 1200,
) -> ContextPruneResult:
    """Keep only scoped, latest context and remove stale tool-result blocks."""
    before = estimate_tokens(data)
    cleaned = dict(data)
    removed = []

    if keep_latest_tool_result:
        tool_results = cleaned.get("tool_results")
        if isinstance(tool_results, list) and len(tool_results) > 1:
            cleaned["tool_results"] = [tool_results[-1]]
            removed.append("old_tool_results")

    old_rag = cleaned.get("old_rag_hits")
    if old_rag:
        cleaned.pop("old_rag_hits", None)
        removed.append("old_rag_hits")

    old_feedback = cleaned.get("old_review_feedback")
    if old_feedback:
        cleaned.pop("old_review_feedback", None)
        removed.append("old_review_feedback")

    after = estimate_tokens(cleaned)
    if after > max_context_tokens:
        cleaned = _compact_for_budget(cleaned, max_context_tokens)
        removed.append("context_budget_applied")
        after = estimate_tokens(cleaned)

    return ContextPruneResult(
        data=cleaned,
        before_tokens=before,
        after_tokens=after,
        removed_items=tuple(removed),
    )


def scoped_context(
    data: dict,
    *,
    required_fields: tuple[str, ...],
    max_context_tokens: int = 1200,
) -> ContextPruneResult:
    before = estimate_tokens(data)
    scoped = {key: data[key] for key in required_fields if key in data}
    result = prune_context(
        scoped,
        max_context_tokens=max_context_tokens,
    )
    removed = ["non_required_fields"] if len(scoped) < len(data) else []
    return ContextPruneResult(
        data=result.data,
        before_tokens=before,
        after_tokens=result.after_tokens,
        removed_items=tuple(removed) + result.removed_items,
    )


def prune_codebase_context(
    contents: list[dict],
    *,
    max_files: int = 8,
    max_chars_per_file: int = 4000,
) -> ContextPruneResult:
    before = estimate_tokens(contents)
    kept = []
    removed = []
    for item in contents[:max_files]:
        text = item.get("text", "")
        if len(text) > max_chars_per_file:
            text = text[:max_chars_per_file] + "...[TRUNCATED]"
            removed.append(f"truncated:{item.get('path', 'unknown')}")
        kept.append({**item, "text": text})
    if len(contents) > max_files:
        removed.append("old_codebase_files")
    after = estimate_tokens(kept)
    return ContextPruneResult(
        data={"contents": kept},
        before_tokens=before,
        after_tokens=after,
        removed_items=tuple(removed),
    )


def prune_codebase_context_by_relevance(
    contents: list[dict],
    query: str,
    *,
    max_files: int = 8,
    max_chars_per_file: int = 4000,
) -> ContextPruneResult:
    from ai_req_workflow.agents.codebase_relevance import relevant_codebase_context

    before = estimate_tokens(contents)
    kept, details = relevant_codebase_context(
        contents,
        query,
        max_files=max_files,
        max_chars_per_file=max_chars_per_file,
    )
    after = estimate_tokens(kept)
    return ContextPruneResult(
        data={"contents": kept},
        before_tokens=before,
        after_tokens=after,
        removed_items=tuple(details["removed_items"]),
    )


def _compact_for_budget(data: dict, max_context_tokens: int) -> dict:
    compact = dict(data)
    for key in (
        "evidence",
        "rag_hits",
        "memory",
        "tool_results",
        "old_rag_hits",
        "old_review_feedback",
    ):
        if key in compact:
            compact.pop(key, None)
    if estimate_tokens(compact) <= max_context_tokens:
        return compact

    total_strings = _count_strings(compact)
    char_budget = max(
        20,
        (max_context_tokens * 4 - 120) // max(1, total_strings),
    )
    return _truncate_nested(compact, char_budget)


def _count_strings(value) -> int:
    if isinstance(value, str):
        return 1
    if isinstance(value, dict):
        return sum(_count_strings(item) for item in value.values())
    if isinstance(value, list):
        return sum(_count_strings(item) for item in value)
    return 0


def _truncate_nested(value, char_budget: int):
    if isinstance(value, str):
        if len(value) > char_budget:
            return value[:char_budget] + "...[TRUNCATED]"
        return value
    if isinstance(value, dict):
        return {
            key: _truncate_nested(item, char_budget)
            for key, item in value.items()
        }
    if isinstance(value, list):
        return [_truncate_nested(item, char_budget) for item in value]
    return value
