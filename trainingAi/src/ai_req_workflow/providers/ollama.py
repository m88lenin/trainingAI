import json
from urllib.request import Request, urlopen
from .base import LLMResult


class OllamaProvider:
    def __init__(self, url: str, model: str):
        self.url = url
        self.model = model

    def generate(self, system: str, few_shot: str, user: str) -> LLMResult:
        body = json.dumps(
            {
                "model": self.model,
                "stream": False,
                "messages": [
                    {"role": "system", "content": system},
                    {"role": "assistant", "content": few_shot},
                    {"role": "user", "content": user},
                ],
            }
        ).encode("utf-8")
        request = Request(
            self.url,
            data=body,
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        with urlopen(request, timeout=120) as response:
            data = json.loads(response.read().decode("utf-8"))
        message = data["message"]["content"]
        return LLMResult(
            text=message,
            input_tokens=data.get("prompt_eval_count", 0),
            output_tokens=data.get("eval_count", 0),
        )

