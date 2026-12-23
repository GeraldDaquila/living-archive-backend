"""R1 ingress identity and in-process transport receipt acceptance tests."""
import asyncio
import http.client
import hashlib
import io
import urllib.error

import provider_evidence
import provider_bank
from pinecone_retrieval_budget import PineconeRequestBudgetMiddleware


def test_outer_asgi_ingress_identity_reaches_request_context():
    observed = {}

    async def app(scope, receive, send):
        observed["scope_id"] = scope["state"]["use_provider_evidence_request_id"]
        observed["context_id"] = provider_evidence.current_request_id()

    middleware = PineconeRequestBudgetMiddleware(app)

    async def run():
        await middleware({"type": "http", "path": "/api/query", "state": {}}, None, None)

    asyncio.run(run())
    assert len(observed["scope_id"]) == 32
    assert all(ch in "0123456789abcdef" for ch in observed["scope_id"])
    assert observed["context_id"] == observed["scope_id"]
    assert provider_evidence.current_request_id() is None


def test_transport_receipt_binds_request_operation_and_physical_attempt(monkeypatch):
    records = []
    provider_evidence.set_observer(records.append)
    request_token = provider_evidence.begin_request("a" * 32)
    operation_token = provider_evidence.begin_operation(
        "general_guide_composition", "groq", "model-test"
    )
    body = b'{"ok":true}'

    class Response(io.BytesIO):
        status = 200

        def __enter__(self):
            return self

        def __exit__(self, *args):
            return False

    monkeypatch.setattr(
        provider_bank.urllib.request, "urlopen",
        lambda request, timeout: Response(body),
    )
    try:
        assert provider_bank._http_json(
            "https://provider.invalid", {}, {}, "groq", "model-test", timeout=2
        ) == {"ok": True}
    finally:
        provider_evidence.end_operation(operation_token)
        provider_evidence.end_request(request_token)
        provider_evidence.set_observer(None)

    assert len(records) == 1
    receipt = records[0]
    assert receipt["request_id"] == "a" * 32
    assert receipt["operation_id"]
    assert receipt["transport_id"]
    assert receipt["transport_id"] != receipt["operation_id"]
    assert receipt["provider"] == "groq"
    assert receipt["model"] == "model-test"
    assert receipt["status_code"] == 200
    assert receipt["body_bytes_captured"] == len(body)
    assert receipt["body_sha256"] == hashlib.sha256(body).hexdigest()
    assert receipt["body_complete"] is True
    assert receipt["parse_outcome"] == "json_parse_succeeded"
    assert "body" not in receipt


def test_http_error_receipt_marks_bounded_prefix_incomplete(monkeypatch):
    records = []
    provider_evidence.set_observer(records.append)
    request_token = provider_evidence.begin_request("b" * 32)
    operation_token = provider_evidence.begin_operation("guide", "groq", "model-test")
    raw = b"x" * 700
    error = urllib.error.HTTPError(
        "https://provider.invalid", 429, "Too Many Requests",
        {"Retry-After": "3"}, io.BytesIO(raw),
    )
    monkeypatch.setattr(
        provider_bank.urllib.request, "urlopen",
        lambda request, timeout: (_ for _ in ()).throw(error),
    )
    try:
        try:
            provider_bank._http_json(
                "https://provider.invalid", {}, {}, "groq", "model-test", timeout=2
            )
            assert False, "expected ProviderCallError"
        except provider_bank.ProviderCallError as exc:
            assert exc.status_code == 429
    finally:
        provider_evidence.end_operation(operation_token)
        provider_evidence.end_request(request_token)
        provider_evidence.set_observer(None)

    receipt = records[0]
    assert receipt["status_code"] == 429
    assert receipt["body_bytes_captured"] == 400
    assert receipt["body_complete"] is False
    assert receipt["outcome"] == "http_error"


def test_malformed_json_retains_transport_digest_and_parse_failure(monkeypatch):
    records = []
    provider_evidence.set_observer(records.append)
    request_token = provider_evidence.begin_request("c" * 32)
    operation_token = provider_evidence.begin_operation("guide", "groq", "model-test")
    raw = b'{"broken":'
    class Response(io.BytesIO):
        status = 200

        def __enter__(self):
            return self

        def __exit__(self, *args):
            return False

    monkeypatch.setattr(
        provider_bank.urllib.request, "urlopen",
        lambda request, timeout: Response(raw),
    )
    try:
        try:
            provider_bank._http_json(
                "https://provider.invalid", {}, {}, "groq", "model-test", timeout=2
            )
            assert False, "expected JSONDecodeError"
        except ValueError:
            pass
    finally:
        provider_evidence.end_operation(operation_token)
        provider_evidence.end_request(request_token)
        provider_evidence.set_observer(None)

    assert len(records) == 1
    assert records[0]["body_sha256"] == hashlib.sha256(raw).hexdigest()
    assert records[0]["body_complete"] is True
    assert records[0]["parse_outcome"] == "json_parse_failed"


def test_observer_failure_never_changes_transport_result(monkeypatch):
    provider_evidence.set_observer(lambda record: (_ for _ in ()).throw(RuntimeError("observer")))
    request_token = provider_evidence.begin_request("d" * 32)
    operation_token = provider_evidence.begin_operation("guide", "groq", "model-test")
    class Response(io.BytesIO):
        status = 200
        def __enter__(self):
            return self
        def __exit__(self, *args):
            return False
    monkeypatch.setattr(
        provider_bank.urllib.request, "urlopen",
        lambda request, timeout: Response(b'{"ok":true}'),
    )
    try:
        assert provider_bank._http_json(
            "https://provider.invalid", {}, {}, "groq", "model-test", timeout=2
        ) == {"ok": True}
    finally:
        provider_evidence.end_operation(operation_token)
        provider_evidence.end_request(request_token)
        provider_evidence.set_observer(None)


def test_network_failure_receipt_is_structured_and_content_free(monkeypatch):
    records = []
    provider_evidence.set_observer(records.append)
    request_token = provider_evidence.begin_request("e" * 32)
    operation_token = provider_evidence.begin_operation("guide", "gemini", "model-test")
    failure = urllib.error.URLError("connection refused")
    monkeypatch.setattr(
        provider_bank.urllib.request, "urlopen",
        lambda request, timeout: (_ for _ in ()).throw(failure),
    )
    try:
        try:
            provider_bank._http_json(
                "https://provider.invalid", {}, {}, "gemini", "model-test", timeout=2
            )
            assert False, "expected ProviderCallError"
        except provider_bank.ProviderCallError as exc:
            assert exc.category == "network_failure"
    finally:
        provider_evidence.end_operation(operation_token)
        provider_evidence.end_request(request_token)
        provider_evidence.set_observer(None)

    assert len(records) == 1
    assert records[0]["request_id"] == "e" * 32
    assert records[0]["status_code"] is None
    assert records[0]["body_bytes_captured"] == 0
    assert records[0]["body_complete"] is False
    assert records[0]["outcome"] == "network_failure"


def test_http_error_body_read_failure_is_not_misreported_complete(monkeypatch):
    records = []
    provider_evidence.set_observer(records.append)
    request_token = provider_evidence.begin_request("f" * 32)
    operation_token = provider_evidence.begin_operation("guide", "groq", "model-test")

    class BrokenBody:
        def read1(self, size):
            raise OSError("body stream interrupted")

        def close(self):
            pass

    error = urllib.error.HTTPError(
        "https://provider.invalid", 502, "Bad Gateway", {}, BrokenBody()
    )
    monkeypatch.setattr(
        provider_bank.urllib.request, "urlopen",
        lambda request, timeout: (_ for _ in ()).throw(error),
    )
    try:
        try:
            provider_bank._http_json(
                "https://provider.invalid", {}, {}, "groq", "model-test", timeout=2
            )
            assert False, "expected ProviderCallError"
        except provider_bank.ProviderCallError as exc:
            assert exc.status_code == 502
    finally:
        provider_evidence.end_operation(operation_token)
        provider_evidence.end_request(request_token)
        provider_evidence.set_observer(None)

    assert len(records) == 1
    assert records[0]["body_bytes_captured"] == 0
    assert records[0]["body_sha256"] is None
    assert records[0]["body_complete"] is False


def test_repeated_physical_calls_get_distinct_transport_ids(monkeypatch):
    records = []
    provider_evidence.set_observer(records.append)
    request_token = provider_evidence.begin_request("1" * 32)
    operation_token = provider_evidence.begin_operation("guide", "groq", "model-test")

    class Response(io.BytesIO):
        status = 200
        def __enter__(self):
            return self
        def __exit__(self, *args):
            return False

    monkeypatch.setattr(
        provider_bank.urllib.request, "urlopen",
        lambda request, timeout: Response(b'{"ok":true}'),
    )
    try:
        for _ in range(2):
            assert provider_bank._http_json(
                "https://provider.invalid", {}, {}, "groq", "model-test", timeout=2
            ) == {"ok": True}
    finally:
        provider_evidence.end_operation(operation_token)
        provider_evidence.end_request(request_token)
        provider_evidence.set_observer(None)

    assert len(records) == 2
    assert records[0]["request_id"] == records[1]["request_id"] == "1" * 32
    assert records[0]["operation_id"] == records[1]["operation_id"]
    assert records[0]["transport_id"] != records[1]["transport_id"]


def test_timeout_receipt_has_no_body_or_status(monkeypatch):
    records = []
    provider_evidence.set_observer(records.append)
    request_token = provider_evidence.begin_request("2" * 32)
    operation_token = provider_evidence.begin_operation("guide", "gemini", "model-test")
    monkeypatch.setattr(
        provider_bank.urllib.request, "urlopen",
        lambda request, timeout: (_ for _ in ()).throw(TimeoutError("deadline")),
    )
    try:
        try:
            provider_bank._http_json(
                "https://provider.invalid", {}, {}, "gemini", "model-test", timeout=2
            )
            assert False, "expected ProviderCallError"
        except provider_bank.ProviderCallError as exc:
            assert exc.category == "timeout"
    finally:
        provider_evidence.end_operation(operation_token)
        provider_evidence.end_request(request_token)
        provider_evidence.set_observer(None)

    assert len(records) == 1
    assert records[0]["request_id"] == "2" * 32
    assert records[0]["status_code"] is None
    assert records[0]["body_sha256"] is None
    assert records[0]["body_complete"] is False
    assert records[0]["outcome"] == "timeout"


def test_installed_stdout_observer_emits_only_allowlisted_transport_metadata(monkeypatch, capsys):
    provider_evidence.install_stdout_observer()
    request_token = provider_evidence.begin_request("9" * 32)
    operation_token = provider_evidence.begin_operation(
        "general_guide_composition", "groq", "model-test"
    )
    body = b'{"private_response":"must_not_be_logged"}'

    class Response(io.BytesIO):
        status = 200

        def __enter__(self):
            return self

        def __exit__(self, *args):
            return False

    monkeypatch.setattr(
        provider_bank.urllib.request, "urlopen",
        lambda request, timeout: Response(body),
    )
    try:
        assert provider_bank._http_json(
            "https://provider.invalid", {}, {}, "groq", "model-test", timeout=2
        ) == {"private_response": "must_not_be_logged"}
    finally:
        provider_evidence.end_operation(operation_token)
        provider_evidence.end_request(request_token)
        provider_evidence.set_observer(None)

    output = capsys.readouterr().out
    assert output.startswith("USE provider transport receipt: ")
    import json
    receipt = json.loads(output.split(": ", 1)[1])
    assert receipt["request_id"] == "9" * 32
    assert receipt["provider"] == "groq"
    assert receipt["status_code"] == 200
    assert receipt["body_sha256"] == hashlib.sha256(body).hexdigest()
    assert "private_response" not in output
    assert "must_not_be_logged" not in output
    assert set(receipt) == {
        "transport_id", "request_id", "operation_id", "operation", "provider",
        "model", "status_code", "body_bytes_captured", "body_sha256",
        "body_complete", "outcome", "parse_outcome", "elapsed_seconds",
    }

def test_application_startup_installs_stdout_receipt_observer(monkeypatch, capsys):
    import json
    from fastapi.testclient import TestClient
    import main

    # Keep the unrelated provider-health warmup on its non-Render path.
    monkeypatch.delenv("RENDER_SERVICE_ID", raising=False)
    private_body = b"startup-private-provider-response"
    with TestClient(main.app):
        provider_evidence.record_transport(
            status_code=200,
            body=private_body,
            body_complete=True,
            outcome="response_received",
        )

    output = capsys.readouterr().out
    prefix = "USE provider transport receipt: "
    receipt_line = next(
        line for line in output.splitlines() if line.startswith(prefix)
    )
    receipt = json.loads(receipt_line[len(prefix):])
    assert receipt["status_code"] == 200
    assert receipt["body_sha256"] == hashlib.sha256(private_body).hexdigest()
    assert "startup-private-provider-response" not in output
    assert set(receipt) == {
        "transport_id", "request_id", "operation_id", "operation", "provider",
        "model", "status_code", "body_bytes_captured", "body_sha256",
        "body_complete", "outcome", "parse_outcome", "elapsed_seconds",
    }

def test_http_error_incomplete_read_still_emits_incomplete_receipt(monkeypatch):
    records = []
    provider_evidence.set_observer(records.append)
    request_token = provider_evidence.begin_request("7" * 32)
    operation_token = provider_evidence.begin_operation("guide", "groq", "model-test")

    class BrokenBody:
        def read1(self, size):
            raise http.client.IncompleteRead(b"partial", 700)

        def close(self):
            pass

    error = urllib.error.HTTPError(
        "https://provider.invalid", 503, "Service Unavailable", {}, BrokenBody()
    )
    monkeypatch.setattr(
        provider_bank.urllib.request, "urlopen",
        lambda request, timeout: (_ for _ in ()).throw(error),
    )
    try:
        try:
            provider_bank._http_json(
                "https://provider.invalid", {}, {}, "groq", "model-test", timeout=2
            )
            assert False, "expected ProviderCallError"
        except provider_bank.ProviderCallError as exc:
            assert exc.status_code == 503
    finally:
        provider_evidence.end_operation(operation_token)
        provider_evidence.end_request(request_token)
        provider_evidence.set_observer(None)

    assert len(records) == 1
    assert records[0]["status_code"] == 503
    assert records[0]["body_bytes_captured"] == 0
    assert records[0]["body_sha256"] is None
    assert records[0]["body_complete"] is False
    assert records[0]["outcome"] == "http_error"


def test_successful_response_incomplete_read_emits_incomplete_receipt(monkeypatch, capsys):
    import json

    partial = b'private-partial-provider-body'
    provider_evidence.install_stdout_observer()
    request_token = provider_evidence.begin_request("8" * 32)
    operation_token = provider_evidence.begin_operation("guide", "groq", "model-test")

    class BrokenBody:
        status = 200

        def __enter__(self):
            return self

        def __exit__(self, *args):
            return False

        def read1(self, size):
            raise http.client.IncompleteRead(partial, 700)

    monkeypatch.setattr(
        provider_bank.urllib.request, "urlopen",
        lambda request, timeout: BrokenBody(),
    )
    try:
        try:
            provider_bank._http_json(
                "https://provider.invalid", {}, {}, "groq", "model-test", timeout=2
            )
            assert False, "expected the original IncompleteRead to propagate"
        except http.client.IncompleteRead as exc:
            assert exc.partial == partial
    finally:
        provider_evidence.end_operation(operation_token)
        provider_evidence.end_request(request_token)
        provider_evidence.set_observer(None)

    output = capsys.readouterr().out
    prefix = "USE provider transport receipt: "
    receipt_lines = [
        line for line in output.splitlines() if line.startswith(prefix)
    ]
    assert len(receipt_lines) == 1
    receipt = json.loads(receipt_lines[0][len(prefix):])
    assert receipt["status_code"] == 200
    assert receipt["body_bytes_captured"] == len(partial)
    assert receipt["body_sha256"] == hashlib.sha256(partial).hexdigest()
    assert receipt["body_complete"] is False
    assert receipt["outcome"] == "response_read_failure"
    assert receipt["parse_outcome"] == "not_applicable"
    assert receipt["transport_id"]
    assert receipt["operation_id"]
    assert receipt["transport_id"] != receipt["operation_id"]
    assert partial.decode("ascii") not in output


def test_successful_response_read1_eof_with_remaining_content_length_is_incomplete(monkeypatch, capsys):
    import json

    partial = b'private-truncated-response'
    provider_evidence.install_stdout_observer()
    request_token = provider_evidence.begin_request("6" * 32)
    operation_token = provider_evidence.begin_operation("guide", "groq", "model-test")

    class TruncatedBody:
        status = 200
        # Mirrors HTTPResponse.length after the peer closes before the
        # declared Content-Length has been received.
        length = 700

        def __init__(self):
            self.read_count = 0

        def __enter__(self):
            return self

        def __exit__(self, *args):
            return False

        def read1(self, size):
            self.read_count += 1
            return partial if self.read_count == 1 else b""

    monkeypatch.setattr(
        provider_bank.urllib.request, "urlopen",
        lambda request, timeout: TruncatedBody(),
    )
    try:
        try:
            provider_bank._http_json(
                "https://provider.invalid", {}, {}, "groq", "model-test", timeout=2
            )
            assert False, "expected truncated Content-Length to raise IncompleteRead"
        except http.client.IncompleteRead as exc:
            assert exc.partial == partial
            assert exc.expected == 700
    finally:
        provider_evidence.end_operation(operation_token)
        provider_evidence.end_request(request_token)
        provider_evidence.set_observer(None)

    output = capsys.readouterr().out
    prefix = "USE provider transport receipt: "
    receipt_lines = [
        line for line in output.splitlines() if line.startswith(prefix)
    ]
    assert len(receipt_lines) == 1
    receipt = json.loads(receipt_lines[0][len(prefix):])
    assert receipt["status_code"] == 200
    assert receipt["body_bytes_captured"] == len(partial)
    assert receipt["body_sha256"] == hashlib.sha256(partial).hexdigest()
    assert receipt["body_complete"] is False
    assert receipt["outcome"] == "response_read_failure"
    assert receipt["parse_outcome"] == "not_applicable"
    assert partial.decode("ascii") not in output


def test_successful_response_real_httpresponse_truncated_content_length(monkeypatch):
    import socket

    partial = b'private-real-httpresponse-truncation'
    client, peer = socket.socketpair()
    try:
        peer.sendall(
            b"HTTP/1.1 200 OK\\r\\n"
            b"Content-Length: 700\\r\\n"
            b"Connection: close\\r\\n\\r\\n" + partial
        )
    finally:
        peer.close()

    response = http.client.HTTPResponse(client)
    response.begin()
    assert response.status == 200
    assert response.length == 700
    # Confirm the stdlib's actual behavior: read1 returns the partial bytes,
    # then EOF without raising while the declared body length remains positive.
    assert response.read1(65536) == partial
    assert response.length == 700 - len(partial)
    assert response.read1(65536) == b""
    assert response.length == 700 - len(partial)

    # Recreate the same response for the provider-bank call, since the
    # observations above consumed the first response body.
    client.close()
    client2, peer2 = socket.socketpair()
    try:
        peer2.sendall(
            b"HTTP/1.1 200 OK\\r\\n"
            b"Content-Length: 700\\r\\n"
            b"Connection: close\\r\\n\\r\\n" + partial
        )
    finally:
        peer2.close()
    real_response = http.client.HTTPResponse(client2)
    real_response.begin()
    monkeypatch.setattr(
        provider_bank.urllib.request, "urlopen",
        lambda request, timeout: real_response,
    )

    records = []
    provider_evidence.set_observer(records.append)
    request_token = provider_evidence.begin_request("5" * 32)
    operation_token = provider_evidence.begin_operation("guide", "groq", "model-test")
    try:
        try:
            provider_bank._http_json(
                "https://provider.invalid", {}, {}, "groq", "model-test", timeout=2
            )
            assert False, "expected real HTTPResponse truncation to raise IncompleteRead"
        except http.client.IncompleteRead as exc:
            assert exc.partial == partial
            assert exc.expected == 700 - len(partial)
    finally:
        provider_evidence.end_operation(operation_token)
        provider_evidence.end_request(request_token)
        provider_evidence.set_observer(None)
        client2.close()

    assert len(records) == 1
    assert records[0]["status_code"] == 200
    assert records[0]["body_bytes_captured"] == len(partial)
    assert records[0]["body_sha256"] == hashlib.sha256(partial).hexdigest()
    assert records[0]["body_complete"] is False
    assert records[0]["outcome"] == "response_read_failure"
    assert records[0]["parse_outcome"] == "not_applicable"
