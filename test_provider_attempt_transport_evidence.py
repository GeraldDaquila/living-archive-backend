"""E2E contract checks for attempt-bound Provider Bank transport evidence."""
import hashlib
import json
from unittest.mock import patch

import provider_bank
import provider_gateway_service


class _FakeResponse:
    status = 200
    def __init__(self, body):
        self.body = body
        self.offset = 0
    def __enter__(self):
        return self
    def __exit__(self, *args):
        return False
    def read1(self, size):
        chunk = self.body[self.offset:self.offset + size]
        self.offset += len(chunk)
        return chunk


def test_http_json_binds_complete_raw_body_to_active_physical_attempt():
    body = b'{"choices":[{"message":{"content":"{\"response\":\"hello\"}"}}]}'
    evidence = []
    id_token = provider_bank._PROVIDER_ATTEMPT_ID.set("attempt-test-01")
    evidence_token = provider_bank._PROVIDER_ATTEMPT_EVIDENCE.set(evidence)
    try:
        with patch.object(provider_bank.urllib.request, "urlopen", return_value=_FakeResponse(body)):
            parsed = provider_bank._http_json(
                "https://provider.invalid/v1", {}, {"test": True},
                "fake-provider", "fake-model", timeout=5,
            )
    finally:
        provider_bank._PROVIDER_ATTEMPT_EVIDENCE.reset(evidence_token)
        provider_bank._PROVIDER_ATTEMPT_ID.reset(id_token)
    assert parsed["choices"][0]["message"]["content"] == '{"response":"hello"}'
    assert len(evidence) == 1
    assert evidence[0] == {
        "evidence_class": "raw_http_response_body",
        "provider": "fake-provider",
        "model": "fake-model",
        "http_status": 200,
        "body_bytes": len(body),
        "body_sha256": hashlib.sha256(body).hexdigest(),
        "body_complete": True,
        "response_received": True,
        "logical_attempt_id": "attempt-test-01",
        "physical_response_id": evidence[0]["physical_response_id"],
    }
    assert evidence[0]["physical_response_id"]


def test_gateway_rejects_attempt_id_or_accepted_payload_digest_mismatch():
    parsed = {"response": "accepted text"}
    digest = hashlib.sha256(
        json.dumps(parsed, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode()
    ).hexdigest()
    bad_evidence = {
        "evidence_version": "provider-attempt-transport-v1",
        "selected_attempt_id": "attempt-other",
        "provider": "fake-provider",
        "model": "fake-model",
        "accepted_payload_sha256": digest,
        "evidence_complete": True,
    }
    route_result = {
        "parsed": parsed,
        "provider": "fake-provider",
        "model": "fake-model",
        "preference_order": [],
        "_provider_invocation_id": "attempt-selected",
        "provider_transport_evidence": bad_evidence,
    }
    with patch.object(provider_gateway_service, "provider_bank_route", return_value=route_result):
        result = provider_gateway_service.execute(
            operation="hrn_relational",
            messages=[{"role": "user", "content": "test"}],
            max_tokens=128,
            use_core=True,
        )
    assert result["ok"] is False
    assert result["error"] == "provider_transport_evidence_invalid"
    assert "result" not in result


def test_gateway_accepts_matching_attempt_and_accepted_payload_digest():
    parsed = {"response": "accepted text"}
    digest = hashlib.sha256(
        json.dumps(parsed, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode()
    ).hexdigest()
    evidence = {
        "evidence_version": "provider-attempt-transport-v1",
        "selected_attempt_id": "attempt-selected",
        "provider": "fake-provider",
        "model": "fake-model",
        "candidate_output_sha256": "c" * 64,
        "accepted_payload_sha256": digest,
        "evidence_complete": True,
        "evidence_records": [{
            "logical_attempt_id": "attempt-selected",
            "physical_response_id": "physical-response-01",
            "response_received": True,
            "evidence_class": "raw_http_response_body",
            "body_complete": True,
            "http_status": 200,
            "body_bytes": 42,
            "body_sha256": "a" * 64,
            "candidate_output_sha256": "c" * 64,
        }],
    }
    route_result = {
        "parsed": parsed,
        "provider": "fake-provider",
        "model": "fake-model",
        "preference_order": [],
        "_provider_invocation_id": "attempt-selected",
        "provider_transport_evidence": evidence,
    }
    with patch.object(provider_gateway_service, "provider_bank_route", return_value=route_result):
        result = provider_gateway_service.execute(
            operation="hrn_relational",
            messages=[{"role": "user", "content": "test"}],
            max_tokens=128,
            use_core=True,
        )
    assert result["ok"] is True
    assert result["result"] == parsed
    assert result["provider_transport_evidence"]["selected_attempt_id"] == "attempt-selected"



def test_http_error_excerpt_is_never_marked_as_complete_transport_body():
    import urllib.error

    evidence = []
    id_token = provider_bank._PROVIDER_ATTEMPT_ID.set("attempt-http-error")
    evidence_token = provider_bank._PROVIDER_ATTEMPT_EVIDENCE.set(evidence)
    error = urllib.error.HTTPError(
        "https://provider.invalid/v1", 429, "rate limited",
        {"Retry-After": "2"}, _FakeResponse(b'{"error":"rate limit"}'),
    )
    try:
        with patch.object(provider_bank.urllib.request, "urlopen", side_effect=error):
            try:
                provider_bank._http_json(
                    "https://provider.invalid/v1", {}, {"test": True},
                    "fake-provider", "fake-model", timeout=5,
                )
            except provider_bank.ProviderCallError:
                pass
            else:
                raise AssertionError("HTTP 429 should remain a provider call failure")
    finally:
        provider_bank._PROVIDER_ATTEMPT_EVIDENCE.reset(evidence_token)
        provider_bank._PROVIDER_ATTEMPT_ID.reset(id_token)
    assert len(evidence) == 1
    assert evidence[0]["evidence_class"] == "raw_http_error_body_excerpt"
    assert evidence[0]["http_status"] == 429
    assert evidence[0]["response_received"] is True
    assert evidence[0]["body_complete"] is False
    assert evidence[0]["logical_attempt_id"] == "attempt-http-error"
    assert evidence[0]["physical_response_id"]


def test_transport_records_get_distinct_physical_ids_under_same_logical_attempt():
    evidence = []
    id_token = provider_bank._PROVIDER_ATTEMPT_ID.set("logical-attempt-01")
    evidence_token = provider_bank._PROVIDER_ATTEMPT_EVIDENCE.set(evidence)
    try:
        provider_bank._record_transport_evidence({"response_received": True, "evidence_class": "first"})
        provider_bank._record_transport_evidence({"response_received": True, "evidence_class": "retry"})
    finally:
        provider_bank._PROVIDER_ATTEMPT_EVIDENCE.reset(evidence_token)
        provider_bank._PROVIDER_ATTEMPT_ID.reset(id_token)
    assert len(evidence) == 2
    assert {record["logical_attempt_id"] for record in evidence} == {"logical-attempt-01"}
    assert len({record["physical_response_id"] for record in evidence}) == 2


def test_groq_sdk_retries_disabled_even_without_timeout_override():
    class _Completion:
        def create(self, **kwargs):
            return type("Response", (), {
                "usage": None,
                "choices": [type("Choice", (), {
                    "message": type("Message", (), {"content": '{"response":"ok"}'})(),
                    "finish_reason": "stop",
                })()],
            })()

    class _Chat:
        completions = _Completion()

    class _Client:
        chat = _Chat()
        def __init__(self):
            self.options = None
        def with_options(self, **kwargs):
            self.options = kwargs
            return self

    client = _Client()
    core = type("Core", (), {"groq_client": client})()
    output = provider_bank._groq(
        core, "fake-model", [{"role": "user", "content": "hello"}],
        128, schema={"type": "object"}, timeout=None,
    )
    assert str(output) == '{"response":"ok"}'
    assert client.options is not None
    assert client.options["max_retries"] == 0
    assert 1 <= client.options["timeout"] <= 10


def test_gateway_rejects_transport_body_not_bound_to_selected_candidate_output():
    parsed = {"response": "accepted text"}
    digest = hashlib.sha256(json.dumps(parsed, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode()).hexdigest()
    evidence = {
        "evidence_version": "provider-attempt-transport-v1",
        "selected_attempt_id": "attempt-selected",
        "provider": "fake-provider", "model": "fake-model",
        "candidate_output_sha256": "e" * 64,
        "accepted_payload_sha256": digest, "evidence_complete": True,
        "evidence_records": [{
            "logical_attempt_id": "attempt-selected", "physical_response_id": "physical-response-02",
            "response_received": True, "evidence_class": "raw_http_response_body",
            "body_complete": True, "http_status": 200, "body_bytes": 42,
            "body_sha256": "a" * 64, "candidate_output_sha256": "f" * 64,
        }],
    }
    route_result = {"parsed": parsed, "provider": "fake-provider", "model": "fake-model",
        "preference_order": [], "_provider_invocation_id": "attempt-selected",
        "provider_transport_evidence": evidence}
    with patch.object(provider_gateway_service, "provider_bank_route", return_value=route_result):
        result = provider_gateway_service.execute(operation="hrn_relational",
            messages=[{"role": "user", "content": "test"}], max_tokens=128, use_core=True)
    assert result["ok"] is False
    assert result["error"] == "provider_transport_evidence_invalid"
    assert "result" not in result


def test_gateway_rejects_sdk_exposed_text_without_raw_transport_proof():
    parsed = {"response": "SDK result only"}
    digest = hashlib.sha256(
        json.dumps(parsed, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode()
    ).hexdigest()
    evidence = {
        "evidence_version": "provider-attempt-transport-v1",
        "selected_attempt_id": "attempt-sdk-only",
        "provider": "fake-provider",
        "model": "fake-model",
        "accepted_payload_sha256": digest,
        "evidence_complete": True,
        "evidence_records": [{
            "logical_attempt_id": "attempt-sdk-only",
            "physical_response_id": "sdk-response-01",
            "response_received": True,
            "evidence_class": "sdk_exposed_model_content",
            "body_complete": None,
            "body_bytes": 14,
            "body_sha256": "b" * 64,
            "candidate_output_sha256": "d" * 64,
        }],
    }
    route_result = {
        "parsed": parsed,
        "provider": "fake-provider",
        "model": "fake-model",
        "preference_order": [],
        "_provider_invocation_id": "attempt-sdk-only",
        "provider_transport_evidence": evidence,
    }
    with patch.object(provider_gateway_service, "provider_bank_route", return_value=route_result):
        result = provider_gateway_service.execute(
            operation="hrn_relational",
            messages=[{"role": "user", "content": "test"}],
            max_tokens=128,
            use_core=True,
        )
    assert result["ok"] is False
    assert result["error"] == "provider_transport_evidence_invalid"
    assert "result" not in result
