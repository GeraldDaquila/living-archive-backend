"""R2 Groq SDK retry-policy and receipt acceptance tests."""
from types import SimpleNamespace

import provider_bank
import provider_evidence


class _FakeGroqClient:
    def __init__(self, response=None, error=None):
        self.response = response
        self.error = error
        self.options = []
        self.create_calls = 0
        self.chat = SimpleNamespace(
            completions=SimpleNamespace(create=self.create)
        )

    def with_options(self, **kwargs):
        self.options.append(kwargs)
        return self

    def create(self, **kwargs):
        self.create_calls += 1
        self.request_kwargs = kwargs
        if self.error is not None:
            raise self.error
        return self.response


def _response():
    return SimpleNamespace(
        usage=SimpleNamespace(completion_tokens=17),
        choices=[
            SimpleNamespace(
                message=SimpleNamespace(content='{"accepted": true}'),
                finish_reason="stop",
            )
        ],
    )


def test_groq_sdk_retries_disabled_without_timeout_override():
    records = []
    provider_evidence.set_observer(records.append)
    client = _FakeGroqClient(response=_response())
    try:
        result = provider_bank._groq(
            SimpleNamespace(groq_client=client),
            "model-test",
            [{"role": "user", "content": "test"}],
            64,
        )
    finally:
        provider_evidence.set_observer(None)

    assert client.options == [{"max_retries": 0}]
    assert client.create_calls == 1
    assert str(result) == '{"accepted": true}'
    assert result.completion_tokens == 17
    assert len(records) == 1
    receipt = records[0]
    assert receipt["transport_kind"] == "groq_sdk"
    assert receipt["retry_policy"] == "sdk_retries_disabled"
    assert receipt["outcome"] == "sdk_response_received"
    assert receipt["body_bytes_captured"] == 0
    assert receipt["body_sha256"] is None
    assert receipt["body_complete"] is False


def test_groq_sdk_retries_disabled_and_timeout_preserved():
    client = _FakeGroqClient(response=_response())
    provider_bank._groq(
        SimpleNamespace(groq_client=client),
        "model-test",
        [{"role": "user", "content": "test"}],
        64,
        timeout=3.5,
    )
    assert client.options == [{"max_retries": 0, "timeout": 3.5}]
    assert client.create_calls == 1


def test_groq_sdk_error_emits_metadata_only_receipt():
    class SDKError(RuntimeError):
        status_code = 503

    records = []
    provider_evidence.set_observer(records.append)
    client = _FakeGroqClient(error=SDKError("upstream unavailable"))
    try:
        try:
            provider_bank._groq(
                SimpleNamespace(groq_client=client),
                "model-test",
                [{"role": "user", "content": "test"}],
                64,
            )
        except SDKError:
            pass
        else:
            raise AssertionError("SDK error should propagate to Provider Bank")
    finally:
        provider_evidence.set_observer(None)

    assert client.options == [{"max_retries": 0}]
    assert client.create_calls == 1
    assert len(records) == 1
    receipt = records[0]
    assert receipt["transport_kind"] == "groq_sdk"
    assert receipt["retry_policy"] == "sdk_retries_disabled"
    assert receipt["status_code"] == 503
    assert receipt["outcome"] == "sdk_error"
    assert receipt["parse_outcome"] == "sdk_exception"
    assert receipt["body_bytes_captured"] == 0
    assert receipt["body_sha256"] is None
    assert receipt["body_complete"] is False
