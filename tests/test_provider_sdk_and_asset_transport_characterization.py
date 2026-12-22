"""Deterministic characterization of Groq SDK retry configuration and Gemini vision transport cardinality.

All clients and network responses are synthetic. No external provider or asset is contacted.
"""
from types import SimpleNamespace

import provider_bank


def _groq_response():
    return SimpleNamespace(
        usage=SimpleNamespace(completion_tokens=5),
        choices=[SimpleNamespace(
            message=SimpleNamespace(content="synthetic groq answer"),
            finish_reason="stop",
        )],
    )


class _GroqClient:
    def __init__(self, calls, options=None):
        self.calls = calls
        self.options = options
        self.chat = SimpleNamespace(
            completions=SimpleNamespace(create=self._create)
        )

    def _create(self, **kwargs):
        self.calls.append({"kind": "sdk_create", "options": self.options, "kwargs": kwargs})
        return _groq_response()

    def with_options(self, **kwargs):
        self.calls.append({"kind": "with_options", "options": kwargs})
        return _GroqClient(self.calls, options=kwargs)


def test_groq_without_timeout_does_not_explicitly_disable_sdk_retries():
    calls = []
    client = _GroqClient(calls)
    core = SimpleNamespace(groq_client=client)

    result = provider_bank._groq(
        core, "llama-3.3-70b-versatile",
        [{"role": "user", "content": "synthetic"}], 64,
        schema={"mode": "text"}, timeout=None,
    )

    assert result.text == "synthetic groq answer"
    assert [call["kind"] for call in calls] == ["sdk_create"]
    assert calls[0]["options"] is None


def test_groq_with_timeout_requests_zero_sdk_retries():
    calls = []
    client = _GroqClient(calls)
    core = SimpleNamespace(groq_client=client)

    result = provider_bank._groq(
        core, "llama-3.3-70b-versatile",
        [{"role": "user", "content": "synthetic"}], 64,
        schema={"mode": "text"}, timeout=2.5,
    )

    assert result.text == "synthetic groq answer"
    assert calls[0] == {
        "kind": "with_options",
        "options": {"timeout": 2.5, "max_retries": 0},
    }
    assert calls[1]["kind"] == "sdk_create"
    assert calls[1]["options"] == {"timeout": 2.5, "max_retries": 0}


def test_gemini_vision_asset_get_and_inference_post_are_separate(monkeypatch):
    events = []

    class _Headers:
        def get_content_type(self):
            return "image/jpeg"

    class _AssetResponse:
        headers = _Headers()

        def __enter__(self):
            return self

        def __exit__(self, *args):
            return False

        def read(self, size=-1):
            events.append(("asset_read", size))
            return b"synthetic-image-bytes"

    def fake_urlopen(request, timeout=None):
        events.append(("asset_get", request.full_url, timeout))
        return _AssetResponse()

    def fake_http_json(url, headers, payload, provider, model, timeout=None):
        events.append(("inference_post", provider, model, timeout))
        return {
            "candidates": [{
                "content": {"parts": [{"text": "synthetic gemini answer"}]},
                "finishReason": "STOP",
            }]
        }

    monkeypatch.setattr(provider_bank.urllib.request, "urlopen", fake_urlopen)
    monkeypatch.setattr(provider_bank, "_http_json", fake_http_json)

    result = provider_bank._gemini(
        "not-a-real-key",
        "gemini-2.5-flash",
        [{
            "role": "user",
            "content": [
                {"type": "text", "text": "Describe this synthetic image."},
                {"type": "image_url", "image_url": {
                    "url": "https://geralddaquila.com/synthetic-test-image.jpg"
                }},
            ],
        }],
        64,
        schema={"mode": "text"},
        timeout=3.0,
    )

    assert result.text == "synthetic gemini answer"
    assert [event[0] for event in events] == [
        "asset_get", "asset_read", "inference_post"
    ]
    assert events[0][1] == "https://geralddaquila.com/synthetic-test-image.jpg"
    assert events[2][1] == "gemini"
