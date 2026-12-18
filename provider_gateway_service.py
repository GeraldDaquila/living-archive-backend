"""Provider-neutral HTTP capability boundary backed exclusively by Provider Bank.

WordPress specialists submit semantic operations and messages. They never choose
a provider, model, credential, or failover path. Provider Bank remains the sole
provider authority.
"""
from __future__ import annotations

import hashlib
import hmac
import os
from typing import Any, Mapping

from fastapi import HTTPException
from provider_bank import (
    CONTRACT_VERSION as PROVIDER_BANK_CONTRACT_VERSION,
    _json_object as parse_provider_json_object,
    route as provider_bank_route,
)

CONTRACT_VERSION = "v1"
ALLOWED_OPERATIONS = frozenset({
    "hrn_relational",
    "hrn_voice_repair",
    "hrn_perception",
    "atlas_finder",
    "atlas_vision",
    "mini_use",
    "stewardship_pathway",
    "living_archive_navigator",
    "fsd_report_composition",
    "safety_conversation",
})

def _shared_secret() -> str:
    return str(os.getenv("USE_PROVIDER_BANK_SHARED_SECRET") or "").strip()


def _previous_shared_secret() -> str:
    """Optional, short-lived overlap credential for coordinated rotation only."""
    return str(os.getenv("USE_PROVIDER_BANK_SHARED_SECRET_PREVIOUS") or "").strip()


def authorize(token: str | None) -> None:
    current = _shared_secret()
    if not current:
        raise HTTPException(status_code=503, detail="Provider Bank gateway is not configured.")
    supplied = str(token or "").strip()
    previous = _previous_shared_secret()
    accepted = (current, previous) if previous else (current,)
    if not supplied or not any(hmac.compare_digest(supplied, candidate) for candidate in accepted):
        raise HTTPException(status_code=401, detail="Provider Bank gateway authorization failed.")

def validate_request(body: Mapping[str, Any]) -> tuple[str, list[dict[str, str]], int]:
    if str(body.get("contract_version") or "").strip() != CONTRACT_VERSION:
        raise HTTPException(status_code=400, detail="Unsupported Provider Bank gateway contract.")
    operation = str(body.get("operation") or "").strip().casefold()
    if operation not in ALLOWED_OPERATIONS:
        raise HTTPException(status_code=400, detail="Unsupported Provider Bank operation.")
    messages = body.get("messages")
    if not isinstance(messages, list) or not messages:
        raise HTTPException(status_code=400, detail="Provider Bank messages are required.")
    normalized: list[dict[str, str]] = []
    for item in messages:
        if not isinstance(item, Mapping):
            raise HTTPException(status_code=400, detail="Provider Bank message is invalid.")
        role = str(item.get("role") or "user").strip().casefold()
        content = item.get("content")
        if role not in {"system", "user", "assistant"}:
            raise HTTPException(status_code=400, detail="Provider Bank message role is invalid.")
        if not content:
            raise HTTPException(status_code=400, detail="Provider Bank message content is empty.")
        if isinstance(content, str):
            content = content[:16000]
        elif isinstance(content, list):
            content = content[:32]
        else:
            raise HTTPException(status_code=400, detail="Provider Bank message content is invalid.")
        normalized.append({"role": role, "content": content})
    max_tokens = max(128, min(3000, int(body.get("max_tokens") or 600)))
    return operation, normalized, max_tokens

def execute(*, operation: str, messages: list[dict[str, str]], max_tokens: int, use_core: Any, schema: Mapping[str, Any] | None = None) -> dict[str, Any]:
    def parse(raw: str) -> dict[str, Any]:
        import json
        if operation in {"hrn_voice_repair", "safety_conversation"}:
            text = str(raw or "").strip()
            if not text:
                raise ValueError("Provider Bank text response was empty.")
            return {"text": text}
        # Use the Provider Bank's shared parser so fenced/prefixed JSON from a
        # model is normalized consistently instead of being treated as provider outage.
        return parse_provider_json_object(str(raw or "").strip())

    # HRN voice repair is a plain-text contract. Do not let the generic
    # gateway default silently force JSON-object mode for this operation.
    effective_schema = {"mode": "text"} if operation in {"hrn_voice_repair", "safety_conversation"} else schema
    result = provider_bank_route(
        use_core=use_core,
        messages=messages,
        max_tokens=max_tokens,
        parse=parse,
        operation=operation,
        schema=effective_schema,
    )
    if not result:
        return {
            "ok": False,
            "contract_version": CONTRACT_VERSION,
            "provider_bank_contract": PROVIDER_BANK_CONTRACT_VERSION,
            "operation": operation,
            "error": "provider_bank_exhausted",
        }
    payload = dict(result.get("parsed") or {})
    transport_evidence = result.get("provider_transport_evidence")
    expected_payload_digest = hashlib.sha256(
        __import__("json").dumps(
            payload, sort_keys=True, separators=(",", ":"), ensure_ascii=False
        ).encode("utf-8")
    ).hexdigest()
    selected_attempt_id = str(result.get("_provider_invocation_id") or "")
    evidence_records = (
        transport_evidence.get("evidence_records")
        if isinstance(transport_evidence, Mapping)
        else None
    )
    physical_response_ids = [
        str(record.get("physical_response_id") or "")
        for record in evidence_records
        if isinstance(record, Mapping)
    ] if isinstance(evidence_records, list) else []
    records_bind_selected_attempt = (
        isinstance(evidence_records, list)
        and bool(evidence_records)
        and len(physical_response_ids) == len(evidence_records)
        and all(physical_response_ids)
        and len(set(physical_response_ids)) == len(physical_response_ids)
        and all(
            isinstance(record, Mapping)
            and str(record.get("logical_attempt_id") or "") == selected_attempt_id
            and record.get("response_received") is True
            and str(record.get("candidate_output_sha256") or "") == str(transport_evidence.get("candidate_output_sha256") or "")
            for record in evidence_records
        )
    )
    # SDK-exposed completion text is not wire-level provenance. Require at least
    # one complete successful raw HTTP response record bound to this attempt.
    raw_transport_proof = any(
        isinstance(record, Mapping)
        and record.get("evidence_class") == "raw_http_response_body"
        and record.get("body_complete") is True
        and record.get("http_status") in range(200, 300)
        and isinstance(record.get("body_bytes"), int)
        and record.get("body_bytes", 0) > 0
        and isinstance(record.get("body_sha256"), str)
        and len(record.get("body_sha256", "")) == 64
        and all(char in "0123456789abcdef" for char in record.get("body_sha256", ""))
        for record in evidence_records
    ) if isinstance(evidence_records, list) else False
    if (
        not isinstance(transport_evidence, Mapping)
        or transport_evidence.get("evidence_version") != "provider-attempt-transport-v1"
        or transport_evidence.get("evidence_complete") is not True
        or str(transport_evidence.get("selected_attempt_id") or "") != selected_attempt_id
        or str(transport_evidence.get("accepted_payload_sha256") or "") != expected_payload_digest
        or not records_bind_selected_attempt
        or not raw_transport_proof
    ):
        return {
            "ok": False,
            "contract_version": CONTRACT_VERSION,
            "provider_bank_contract": PROVIDER_BANK_CONTRACT_VERSION,
            "operation": operation,
            "error": "provider_transport_evidence_invalid",
        }
    return {
        "ok": True,
        "contract_version": CONTRACT_VERSION,
        "provider_bank_contract": PROVIDER_BANK_CONTRACT_VERSION,
        "operation": operation,
        "result": payload,
        "provider": str(result.get("provider") or ""),
        "model": str(result.get("model") or ""),
        "preference_order": list(result.get("preference_order") or []),
        "provider_transport_evidence": dict(transport_evidence),
    }
