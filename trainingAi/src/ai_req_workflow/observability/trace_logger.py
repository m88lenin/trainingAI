from datetime import datetime, timezone
from pathlib import Path
import json
from threading import Lock


class TraceLogger:
    def __init__(self, log_dir: Path, run_id: str):
        self.path = (log_dir / f"trace_{run_id}.json").resolve()
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.events: list[dict] = []
        self._lock = Lock()

    def record(self, event: str, **details) -> None:
        entry = {
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "event": event,
            **details,
        }
        with self._lock:
            self.events.append(entry)
            self.path.write_text(
                json.dumps(self.events, ensure_ascii=False, indent=2),
                encoding="utf-8",
            )

