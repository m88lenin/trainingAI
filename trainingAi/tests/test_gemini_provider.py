import json
from ai_req_workflow.providers.gemini import GeminiProvider


class FakeResponse:
    def __enter__(self):
        return self

    def __exit__(self, *args):
        return False

    def read(self) -> bytes:
        return json.dumps(
            {
                "choices": [
                    {
                        "message": {
                            "content": '{"passed": true}',
                        }
                    }
                ],
                "usage": {
                    "prompt_tokens": 12,
                    "completion_tokens": 4,
                },
            }
        ).encode("utf-8")


def test_gemini_provider_sends_three_roles(monkeypatch):
    captured = {}

    def fake_urlopen(request, timeout):
        captured["request"] = request
        captured["timeout"] = timeout
        return FakeResponse()

    monkeypatch.setattr("ai_req_workflow.providers.gemini.urlopen", fake_urlopen)
    provider = GeminiProvider(
        "https://example.test/chat/completions",
        "gemini-test",
        api_key="test-key",
    )
    result = provider.generate("SYSTEM", "FEW_SHOT", "DATA")

    request = captured["request"]
    body = json.loads(request.data.decode("utf-8"))
    assert request.headers["Authorization"] == "Bearer test-key"
    assert body["model"] == "gemini-test"
    assert body["messages"] == [
        {"role": "system", "content": "SYSTEM"},
        {"role": "assistant", "content": "FEW_SHOT"},
        {"role": "user", "content": "DATA"},
    ]
    assert result.text == '{"passed": true}'
    assert result.input_tokens == 12
    assert result.output_tokens == 4


def test_gemini_provider_requires_api_key(monkeypatch):
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    try:
        GeminiProvider("https://example.test", "gemini-test")
    except ValueError as exc:
        assert "GEMINI_API_KEY" in str(exc)
    else:
        raise AssertionError("Missing API key should fail")
