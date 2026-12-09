"""Provider gateway operation-matrix contract tests; no upstream calls."""
from unittest.mock import patch

import pytest
from fastapi import HTTPException

import provider_bank
import provider_gateway_service as gateway


def _synthetic_transport_evidence(parsed, raw, attempt_id):
    """Construct internally consistent transport provenance for gateway unit fixtures."""
    import hashlib
    import json

    digest = lambda value: hashlib.sha256(value).hexdigest()
    canonical_payload = json.dumps(
        parsed, sort_keys=True, separators=(",", ":"), ensure_ascii=False
    ).encode("utf-8")
    raw_output = str(raw).encode("utf-8")
    body = json.dumps(
        {"provider_response": str(raw)}, separators=(",", ":"), ensure_ascii=False
    ).encode("utf-8")
    candidate_digest = digest(raw_output)
    return {
        "evidence_version": "provider-attempt-transport-v1",
        "selected_attempt_id": attempt_id,
        "provider": "synthetic",
        "model": "offline-fake",
        "candidate_output_sha256": candidate_digest,
        "accepted_payload_sha256": digest(canonical_payload),
        "selection_stage": "provider_bank_parse_normalize_validate",
        "evidence_complete": True,
        "evidence_records": [{
            "evidence_class": "raw_http_response_body",
            "provider": "synthetic",
            "model": "offline-fake",
            "http_status": 200,
            "body_bytes": len(body),
            "body_sha256": digest(body),
            "body_complete": True,
            "response_received": True,
            "logical_attempt_id": attempt_id,
            "physical_response_id": "physical-" + attempt_id,
            "candidate_output_sha256": candidate_digest,
        }],
    }




def test_every_gateway_operation_has_provider_bank_contract_and_validates():
    assert gateway.ALLOWED_OPERATIONS
    for operation in sorted(gateway.ALLOWED_OPERATIONS):
        normalized, messages, max_tokens = gateway.validate_request({
            "contract_version": gateway.CONTRACT_VERSION,
            "operation": operation,
            "messages": [{"role": "user", "content": "Synthetic contract probe"}],
            "max_tokens": 1,
        })
        assert normalized == operation
        assert messages == [{"role": "user", "content": "Synthetic contract probe"}]
        assert max_tokens == 128
        # Deterministic safety is gateway-exposed but intentionally bypasses the
        # provider bank. All other operations require a provider-bank contract.
        if operation == "safety_conversation":
            assert operation not in provider_bank.OPERATION_REQUIREMENTS
            continue
        assert operation in provider_bank.OPERATION_REQUIREMENTS
        # Text-only operations intentionally do not participate in the JSON
        # completion-token floor map. Their output contract is validated by
        # the operation-specific text route instead.
        if operation in provider_bank.OPERATION_TOKEN_FLOORS:
            assert provider_bank.OPERATION_TOKEN_FLOORS[operation] >= 128
        else:
            assert operation == "hrn_voice_repair"
            assert provider_bank.OPERATION_REQUIREMENTS[operation] == frozenset(
                {"text_generation", "relational_analysis"}
            )


def test_internal_guide_composition_lane_is_banked_but_not_gateway_exposed():
    operation = "general_guide_composition"
    assert operation in provider_bank.OPERATION_REQUIREMENTS
    assert operation in provider_bank.OPERATION_TOKEN_FLOORS
    assert operation not in gateway.ALLOWED_OPERATIONS


def test_voice_repair_uses_text_contract_and_preserves_operation():
    captured = {}

    def fake_route(**kwargs):
        captured.update(kwargs)
        parsed = {"text": "Synthetic repaired voice."}
        return {
            "parsed": parsed,
            "provider": "synthetic",
            "model": "synthetic-model",
            "preference_order": ["synthetic-model"],
            "_provider_invocation_id": "matrix-voice-attempt",
            "provider_transport_evidence": _synthetic_transport_evidence(
                parsed, "Synthetic repaired voice.", "matrix-voice-attempt"
            ),
        }

    with patch.object(gateway, "provider_bank_route", side_effect=fake_route):
        result = gateway.execute(
            operation="hrn_voice_repair",
            messages=[{"role": "user", "content": "Synthetic text"}],
            max_tokens=128,
            use_core=object(),
        )

    assert captured["operation"] == "hrn_voice_repair"
    assert captured["schema"] == {"mode": "text"}
    assert result["ok"] is True
    assert result["result"]["text"] == "Synthetic repaired voice."


def test_unknown_gateway_operation_fails_closed():
    with pytest.raises(HTTPException) as caught:
        gateway.validate_request({
            "contract_version": gateway.CONTRACT_VERSION,
            "operation": "unregistered_operation",
            "messages": [{"role": "user", "content": "Synthetic probe"}],
        })
    assert caught.value.status_code == 400
