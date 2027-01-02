from dataclasses import dataclass
from pathlib import Path
import hashlib
import json
import secrets


@dataclass(frozen=True)
class ApprovalCapability:
    run_id: str
    file_hashes: dict[str, str]
    token: str


class ApprovalCapabilityStore:
    """One-time capability for irreversible apply action."""

    def __init__(self, root: Path):
        self.path = (root / ".checkpoints" / "approval_capabilities.json").resolve()
        self.path.parent.mkdir(parents=True, exist_ok=True)

    @staticmethod
    def file_hashes(files: dict) -> dict[str, str]:
        return {
            path: hashlib.sha256(text.encode("utf-8")).hexdigest()
            for path, text in files.items()
        }

    def issue(self, run_id: str, files: dict) -> ApprovalCapability:
        capability = ApprovalCapability(
            run_id=run_id,
            file_hashes=self.file_hashes(files),
            token=secrets.token_urlsafe(32),
        )
        data = self._read()
        data[run_id] = {
            "file_hashes": capability.file_hashes,
            "token": capability.token,
            "consumed": False,
        }
        self._write(data)
        return capability

    def consume(
        self,
        run_id: str,
        token: str,
        files: dict,
    ) -> None:
        data = self._read()
        entry = data.get(run_id)
        if not entry:
            raise PermissionError("Apply approval capability not issued")
        if entry.get("consumed"):
            raise PermissionError("Apply approval capability already consumed")
        if entry.get("token") != token:
            raise PermissionError("Apply approval capability token mismatch")
        if entry.get("file_hashes") != self.file_hashes(files):
            raise PermissionError("Apply approval capability files changed")
        entry["consumed"] = True
        self._write(data)

    def validate(
        self,
        token: str,
        relative_path: str,
        text: str,
    ) -> None:
        data = self._read()
        matches = [
            (run_id, entry)
            for run_id, entry in data.items()
            if entry.get("token") == token
        ]
        if not matches:
            raise PermissionError("Apply approval capability token mismatch")
        run_id, entry = matches[0]
        if entry.get("consumed"):
            raise PermissionError("Apply approval capability already consumed")
        expected = entry.get("file_hashes", {}).get(relative_path)
        actual = hashlib.sha256(text.encode("utf-8")).hexdigest()
        if expected != actual:
            raise PermissionError(
                f"Apply approval capability file changed: {relative_path}"
            )

    def _read(self) -> dict:
        if not self.path.is_file():
            return {}
        data = json.loads(self.path.read_text(encoding="utf-8"))
        if not isinstance(data, dict):
            raise ValueError("Approval capability store must be JSON object")
        return data

    def _write(self, data: dict) -> None:
        self.path.write_text(
            json.dumps(data, ensure_ascii=False, indent=2),
            encoding="utf-8",
        )
