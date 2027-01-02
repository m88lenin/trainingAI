from dataclasses import dataclass
from pathlib import Path
import hashlib
import json


@dataclass(frozen=True)
class MemoryEntry:
    key: str
    value: dict


class JsonMemoryStore:
    """Small persistent per-requirement memory for cross-run context."""

    def __init__(self, root: Path):
        self.path = (root / ".memory" / "requirements.json").resolve()
        self.path.parent.mkdir(parents=True, exist_ok=True)

    @staticmethod
    def requirement_key(requirement_text: str) -> str:
        return hashlib.sha256(requirement_text.encode("utf-8")).hexdigest()

    def recall(self, key: str) -> dict:
        if not self.path.is_file():
            return {}
        data = json.loads(self.path.read_text(encoding="utf-8"))
        if not isinstance(data, dict):
            raise ValueError("Memory store must contain a JSON object")
        value = data.get(key, {})
        if not isinstance(value, dict):
            raise ValueError("Memory entry must contain a JSON object")
        return value

    def remember(self, key: str, value: dict) -> None:
        data = {}
        if self.path.is_file():
            data = json.loads(self.path.read_text(encoding="utf-8"))
        if not isinstance(data, dict):
            raise ValueError("Memory store must contain a JSON object")
        data[key] = value
        self.path.write_text(
            json.dumps(data, ensure_ascii=False, indent=2),
            encoding="utf-8",
        )
