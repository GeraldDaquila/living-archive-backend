"""Characterize OpenRouter physical-call count against the current adapter source.

All HTTP responses are synthetic; this module never contacts OpenRouter.
"""
import pytest

import provider_bank


def _response(text="synthetic answer"):
    return {
        "choices": [{
            "message": {"content": text},
            "finish_reason": "stop",
        }],
        "usage": {"completion_tokens": 7},
    }


def test_openrouter_json_success_uses_one_synthetic_transport_call(monkeypatch):
    calls = []

    def fake_http_json(url, headers, payload, provider, model, timeout=None):
        calls.append({"url": url, "payload": dict(payload), "provider": provider})
        return _response()

    monkeypatch.setattr(provider_bank, "_http_json", fake_http_json)
    result = provider_bank._openai_compatible(
        "https://synthetic.invalid/v1",
        "not-a-real-key",
        "openrouter",
        "openrouter/free",
        [{"role": "user", "content": "synthetic"}],
        64,
        schema={"type": "object"},
    )

    assert str(result) == "synthetic answer"
    assert len(calls) == 1
    # Current source intentionally omits response_format for OpenRouter.
    assert "response_format" not in calls[0]["payload"]


def test_openrouter_invalid_response_does_not_reach_retry_guard(monkeypatch):
    calls = []

    def fake_http_json(url, headers, payload, provider, model, timeout=None):
        calls.append({"url": url, "payload": dict(payload), "provider": provider})
        return {}

    monkeypatch.setattr(provider_bank, "_http_json", fake_http_json)
    with pytest.raises(provider_bank.ProviderCallError) as caught:
        provider_bank._openai_compatible(
            "https://synthetic.invalid/v1",
            "not-a-real-key",
            "openrouter",
            "openrouter/free",
            [{"role": "user", "content": "synthetic"}],
            64,
            schema={"type": "object"},
        )

    assert caught.value.category == "invalid_provider_response"
    assert len(calls) == 1
    assert "response_format" not in calls[0]["payload"]
