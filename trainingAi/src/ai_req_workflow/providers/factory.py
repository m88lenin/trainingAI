from .demo import DemoProvider
from .ollama import OllamaProvider
from .gemini import GeminiProvider


def create_provider(
    name: str,
    ollama_url: str,
    ollama_model: str,
    gemini_url: str,
    gemini_model: str,
    gemini_api_key: str | None = None,
):
    if name == "demo":
        return DemoProvider()
    if name == "ollama":
        return OllamaProvider(ollama_url, ollama_model)
    if name == "gemini":
        return GeminiProvider(
            gemini_url,
            gemini_model,
            api_key=gemini_api_key,
        )
    raise ValueError(f"Unknown provider: {name}")
