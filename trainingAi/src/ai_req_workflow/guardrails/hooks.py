from dataclasses import dataclass
from ai_req_workflow.guardrails.input_sanitizer import (
    SanitizedPrompt,
    sanitize_prompt_data,
)


@dataclass(frozen=True)
class GuardrailHookResult:
    prompt: SanitizedPrompt
    parsed: dict | None = None


class GuardrailHooks:
    """Explicit before/after LLM hooks for prompt and output guardrails."""

    def before_llm(self, prompt: str) -> SanitizedPrompt:
        return sanitize_prompt_data(prompt)

    def after_llm(
        self,
        parsed: dict,
        required_fields: tuple[str, ...] = (),
    ) -> dict:
        if not isinstance(parsed, dict):
            raise ValueError("LLM output must be a JSON object")
        missing = set(required_fields) - set(parsed)
        if missing:
            raise ValueError(
                f"LLM output missing required fields: "
                f"{', '.join(sorted(missing))}"
            )
        return parsed

    def enforce_code_rules(self, files: dict) -> None:
        for path, text in files.items():
            lower = text.lower()
            if "api_key" in lower or "password" in lower:
                raise ValueError(
                    f"Generated file contains sensitive identifier: {path}"
                )
            if "pip install " in lower or "npm install " in lower:
                raise ValueError(
                    f"Generated file adds dependency command: {path}"
                )
            if "rm -rf" in lower or "del /s /q" in lower:
                raise ValueError(
                    f"Generated file contains destructive command: {path}"
                )
