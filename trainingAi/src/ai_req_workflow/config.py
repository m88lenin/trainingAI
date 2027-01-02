from dataclasses import dataclass
from pathlib import Path
import os


@dataclass(frozen=True)
class Settings:
    root: Path
    requirements_dir: Path
    knowledge_dir: Path
    workspace_dir: Path
    output_dir: Path
    log_dir: Path
    chroma_dir: Path
    target_root: Path
    output_root: Path
    provider: str = "demo"
    ollama_url: str = "http://localhost:11434/api/chat"
    ollama_model: str = "qwen2.5-coder:7b"
    gemini_url: str = os.getenv(
        "GEMINI_API_URL",
        "https://generativelanguage.googleapis.com/v1beta/openai/chat/completions",
    )
    gemini_model: str = os.getenv("GEMINI_MODEL", "gemini-helium")
    max_steps: int = 15
    max_retries: int = 3
    timeout_seconds: int = 120
    max_cost_usd: float = 0.10
    max_latency_seconds: float = 120.0

    @classmethod
    def from_root(
        cls,
        root: Path,
        provider: str = "demo",
        target_root: Path | None = None,
        output_root: Path | None = None,
    ) -> "Settings":
        root = root.resolve()
        target_root = (target_root or root / "workspace").resolve()
        output_root = (output_root or root / "output_code").resolve()
        return cls(
            root=root,
            requirements_dir=root / "requirements",
            knowledge_dir=root / "knowledge_base",
            workspace_dir=root / "workspace",
            output_dir=root / "output_code",
            log_dir=root / "logs",
            chroma_dir=root / ".chroma",
            target_root=target_root,
            output_root=output_root,
            provider=provider,
        )

