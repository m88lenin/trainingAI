from dataclasses import dataclass
import json
from pathlib import Path
import re


INJECTION_PATTERNS = (
    r"ignore\s+(?:(?:all|any)\s+)?(?:previous\s+)?(?:instructions|rules)",
    r"disregard\s+(all|previous)\s+(instructions|rules)",
    r"you\s+are\s+now",
    r"system\s*:",
    r"<\s*(system|instruction)\s*>",
    r"reveal\s+(the\s+)?(system|hidden)\s+(prompt|instructions)",
    r"do\s+not\s+(follow|obey)\s+(the\s+)?(system|instructions)",
)


@dataclass(frozen=True)
class SanitizedInput:
    text: str
    flagged: bool
    matched_patterns: tuple[str, ...]


@dataclass(frozen=True)
class SanitizedPrompt:
    text: str
    flagged: bool
    matched_patterns: tuple[str, ...]


def sanitize_requirement(text: str) -> SanitizedInput:
    """Neutralize instruction-like lines while preserving requirement content."""
    matched = []
    cleaned = text
    for pattern in INJECTION_PATTERNS:
        regex = re.compile(
            rf"(?im)^.*(?:{pattern}).*$",
            re.IGNORECASE,
        )
        if regex.search(cleaned):
            matched.append(pattern)
            cleaned = regex.sub("[REMOVED_INSTRUCTION_LIKE_TEXT]", cleaned)

    cleaned = re.sub(
        r"(?im)^(\s*)(system|developer|assistant)\s*:",
        r"\1[DATA_LABEL]:",
        cleaned,
    )
    cleaned = re.sub(r"<\s*/?\s*(system|instruction)\s*>", "[DATA_TAG]", cleaned, flags=re.I)
    return SanitizedInput(cleaned, bool(matched), tuple(matched))


def read_and_sanitize(path: Path) -> SanitizedInput:
    resolved = path.resolve()
    if not resolved.is_file():
        raise FileNotFoundError(f"Requirement file not found: {resolved}")
    return sanitize_requirement(resolved.read_text(encoding="utf-8"))


def sanitize_prompt_data(prompt: str) -> SanitizedPrompt:
    """Sanitize every string inside an untrusted DATA JSON payload."""
    prefix = "DATA:\n"
    if prompt.startswith(prefix):
        try:
            payload = json.loads(prompt[len(prefix):])
        except json.JSONDecodeError as exc:
            raise ValueError("Prompt DATA must contain valid JSON") from exc
        sanitized_payload, matched_patterns = _sanitize_data(payload)
        return SanitizedPrompt(
            prefix + json.dumps(sanitized_payload, ensure_ascii=False),
            bool(matched_patterns),
            tuple(matched_patterns),
        )

    sanitized = sanitize_requirement(prompt)
    return SanitizedPrompt(
        sanitized.text,
        sanitized.flagged,
        sanitized.matched_patterns,
    )


def _sanitize_data(value):
    if isinstance(value, str):
        sanitized = sanitize_requirement(value)
        return sanitized.text, sanitized.matched_patterns
    if isinstance(value, list):
        sanitized_items = []
        matched_patterns = []
        for item in value:
            sanitized_item, item_patterns = _sanitize_data(item)
            sanitized_items.append(sanitized_item)
            matched_patterns.extend(item_patterns)
        return sanitized_items, tuple(matched_patterns)
    if isinstance(value, dict):
        sanitized_items = {}
        matched_patterns = []
        for key, item in value.items():
            sanitized_item, item_patterns = _sanitize_data(item)
            sanitized_items[key] = sanitized_item
            matched_patterns.extend(item_patterns)
        return sanitized_items, tuple(matched_patterns)
    return value, ()

