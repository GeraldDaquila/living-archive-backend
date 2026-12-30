"""Tests for raw-response receipt capture in the Groq SDK adapter."""
from types import SimpleNamespace

import provider_bank


class _FakeRawHTTPResponse:
    def __init__(self, body, url, status=200):
        self.content = body
        self.url = url
        self.status_code = status


class _FakeGroqRawResponse:
    def __init__(self, body, url, completion):
        self.http_response = _FakeRawHTTPResponse(body, url)
        self._completion = completion
        self.parsed = False

    def parse(self):
        self.parsed = True
        return self._completion


class _FakeGroqCompletions:
    def __init__(self, raw_response):
        self.with_raw_response = self
        self.raw_response = raw_response
        self.kwargs = None

    def create(self, **kwargs):
        self.kwargs = kwargs
        return self.raw_response


class _FakeGroqClient:
    def __init__(self, raw_response):
        self.chat = SimpleNamespace(
            completions=_FakeGroqCompletions(raw_response)
        )
        self.options = None

    def with_options(self, **kwargs):
        self.options = kwargs
        return self


def _completion():
    return SimpleNamespace(
        usage=SimpleNamespace(completion_tokens=17),
        choices=[
            SimpleNamespace(
                message=SimpleNamespace(content='{"answer":"ok"}'),
                finish_reason="stop",
            )
        ],
    )


def test_groq_captures_raw_http_receipt_before_parsing(monkeypatch):
    body = b'{"choices":[{"message":{"content":"{\\"answer\\":\\"ok\\"}"}}]}'
    endpoint = "https://api.groq.com/openai/v1/chat/completions"
    raw = _FakeGroqRawResponse(body, endpoint, _completion())
    client = _FakeGroqClient(raw)
    core = SimpleNamespace(groq_client=client)

    output = provider_bank._groq(
        core, "openai/gpt-oss-20b", [{"role": "user", "content": "test"}],
        128, schema=None, timeout=2.5,
    )

    assert isinstance(output, provider_bank.ProviderOutput)
    assert str(output) == '{"answer":"ok"}'
    assert output.completion_tokens == 17
    assert output.finish_reason == "stop"
    assert raw.parsed is True
    assert client.options == {"timeout": 2.5, "max_retries": 0}
    receipt = output.transport_receipt
    assert receipt is not None
    assert receipt.provider == "groq"
    assert receipt.model == "openai/gpt-oss-20b"
    assert receipt.endpoint_origin == "https://api.groq.com"
    assert receipt.http_status == 200
    assert receipt.response_length == len(body)
    assert receipt.validate(
        invocation_id=receipt.invocation_id,
        provider="groq",
        model="openai/gpt-oss-20b",
        endpoint=endpoint,
        http_status=200,
        response_bytes=body,
    )


def test_groq_missing_raw_http_evidence_keeps_output_but_no_receipt():
    raw = SimpleNamespace(parse=lambda: _completion())
    client = _FakeGroqClient(raw)
    core = SimpleNamespace(groq_client=client)

    output = provider_bank._groq(
        core, "openai/gpt-oss-20b", [{"role": "user", "content": "test"}],
        128, schema=None, timeout=None,
    )

    assert str(output) == '{"answer":"ok"}'
    assert output.transport_receipt is None


def _assert_evidence_failure_keeps_completion(raw):
    client = _FakeGroqClient(raw)
    core = SimpleNamespace(groq_client=client)

    output = provider_bank._groq(
        core, "openai/gpt-oss-20b", [{"role": "user", "content": "test"}],
        128, schema=None, timeout=None,
    )

    assert str(output) == '{"answer":"ok"}'
    assert output.completion_tokens == 17
    assert output.transport_receipt is None
    assert raw.parsed is True


def test_groq_raising_http_response_property_keeps_completion():
    class RaisingHTTPResponse:
        @property
        def http_response(self):
            raise RuntimeError("raw response accessor failed")

        def __init__(self):
            self.parsed = False

        def parse(self):
            self.parsed = True
            return _completion()

    raw = RaisingHTTPResponse()
    _assert_evidence_failure_keeps_completion(raw)


def test_groq_raising_content_property_keeps_completion():
    class RaisingContent:
        @property
        def content(self):
            raise RuntimeError("content unavailable")

        url = "https://api.groq.com/openai/v1/chat/completions"
        status_code = 200

    class Raw:
        http_response = RaisingContent()

        def __init__(self):
            self.parsed = False

        def parse(self):
            self.parsed = True
            return _completion()

    raw = Raw()
    _assert_evidence_failure_keeps_completion(raw)


def test_groq_unexpected_endpoint_metadata_error_keeps_completion():
    class RaisingURL:
        @property
        def url(self):
            raise RuntimeError("URL metadata unavailable")

        content = b'{"choices":[]}'
        status_code = 200

    class Raw:
        http_response = RaisingURL()

        def __init__(self):
            self.parsed = False

        def parse(self):
            self.parsed = True
            return _completion()

    raw = Raw()
    _assert_evidence_failure_keeps_completion(raw)


def test_groq_invalid_http_status_keeps_completion_without_receipt():
    class Raw(_FakeGroqRawResponse):
        def __init__(self):
            super().__init__(
                b'{"choices":[]}',
                "https://api.groq.com/openai/v1/chat/completions",
                _completion(),
            )
            self.http_response.status_code = 700

    raw = Raw()
    _assert_evidence_failure_keeps_completion(raw)
