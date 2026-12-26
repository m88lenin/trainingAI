import json
import os
from urllib.error import HTTPError
from urllib.request import Request, urlopen
from .base import LLMResult


class GeminiProvider:
    """Gemini AI Studio provider using the OpenAI-compatible REST endpoint."""

    def __init__(self, url: str, model: str, api_key: str | None = None):
        self.url = url
        self.model = model
        self.api_key = api_key or os.getenv("GEMINI_API_KEY")
        if not self.api_key:
            raise ValueError(
                "GEMINI_API_KEY is not set. "
                "Set it in your environment before using --provider gemini."
            )

    def generate(self, system: str, few_shot: str, user: str) -> LLMResult:
        body = json.dumps(
            {
                "model": self.model,
                "messages": [
                    {"role": "system", "content": system},
                    {"role": "assistant", "content": few_shot},
                    {"role": "user", "content": user},
                ],
                "temperature": 0,
            }
        ).encode("utf-8")
        request = Request(
            self.url,
            data=body,
            headers={
                "Authorization": f"Bearer {self.api_key}",
                "Content-Type": "application/json",
            },
            method="POST",
        )
        try:
            with urlopen(request, timeout=120) as response:
                data = json.loads(response.read().decode("utf-8"))
        except HTTPError as exc:
            error_body = exc.read().decode("utf-8", errors="replace")
            raise RuntimeError(
                f"Gemini API request failed ({exc.code}): {error_body[:1000]}"
            ) from exc

        try:
            message = data["choices"][0]["message"]["content"]
        except (KeyError, IndexError, TypeError) as exc:
            raise RuntimeError(f"Unexpected Gemini API response: {data}") from exc
        usage = data.get("usage", {})
        return LLMResult(
            text=message,
            input_tokens=usage.get("prompt_tokens", 0),
            output_tokens=usage.get("completion_tokens", 0),
        )
