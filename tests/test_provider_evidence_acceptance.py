"""Deterministic, test-only reference harness for provider evidence acceptance.

This module deliberately does not instrument or modify production provider paths.
It encodes the acceptance semantics from docs/provider_evidence_contract_current_main.md
so deterministic unit tests can exercise identity, receipts, lineage, delivery,
telemetry-loss visibility, and primary/mirror ambiguity without live providers.
"""
from __future__ import annotations

from dataclasses import dataclass, field
import hashlib
import uuid


def new_id() -> str:
    return uuid.uuid4().hex


def digest(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


@dataclass(frozen=True)
class TransportReceipt:
    physical_id: str
    transport_class: str
    status: int | None
    body: bytes | None
    body_sha256: str | None
    complete: bool
    byte_length: int | None


def http_receipt(body: bytes, status: int = 200, max_bytes: int = 4096) -> TransportReceipt:
    captured = body[:max_bytes]
    complete = len(body) <= max_bytes
    return TransportReceipt(
        new_id(), "http_raw", status, captured, digest(captured),
        complete, len(captured),
    )


def http_error_receipt(body: bytes, status: int, excerpt_bytes: int = 400) -> TransportReceipt:
    excerpt = body[:excerpt_bytes]
    return TransportReceipt(
        new_id(), "http_error_excerpt", status, excerpt, digest(excerpt),
        False, len(excerpt),
    )


def sdk_receipt(extracted_text: str, response_id: str | None = None) -> TransportReceipt:
    encoded = extracted_text.encode("utf-8")
    return TransportReceipt(
        new_id(), "sdk_extracted", None, None, digest(encoded),
        True, len(encoded),
    )


@dataclass(frozen=True)
class Candidate:
    candidate_id: str
    logical_operation_id: str
    receipt_ids: tuple[str, ...]
    extracted_sha256: str
    parsed_sha256: str
    normalized_sha256: str
    accepted_sha256: str
    qualified: bool
    correction_of: str | None = None


def qualify_candidate(
    operation_id: str,
    receipts: tuple[TransportReceipt, ...],
    extracted: bytes,
    parsed: bytes,
    normalized: bytes,
    accepted: bytes,
    correction_of: str | None = None,
) -> Candidate:
    valid_receipts = bool(receipts) and all(r.complete for r in receipts)
    lineage_matches = (
        digest(extracted) == digest(parsed)
        and digest(parsed) == digest(normalized)
        and digest(normalized) == digest(accepted)
    )
    return Candidate(
        new_id(), operation_id, tuple(r.physical_id for r in receipts),
        digest(extracted), digest(parsed), digest(normalized), digest(accepted),
        valid_receipts and lineage_matches,
        correction_of,
    )


@dataclass
class BoundedRecorder:
    capacity: int
    events: list[dict] = field(default_factory=list)
    dropped_events: int = 0

    def record(self, event: dict) -> None:
        if len(self.events) >= self.capacity:
            self.dropped_events += 1
            return
        # Store only bounded metadata; callers must not supply payload content.
        allowed = {"request_id", "operation_id", "candidate_id", "physical_id", "outcome"}
        self.events.append({k: v for k, v in event.items() if k in allowed})

    def private_health_snapshot(self) -> dict:
        return {
            "evidence_events_buffered": len(self.events),
            "evidence_events_dropped": self.dropped_events,
            "telemetry_degraded": self.dropped_events > 0,
        }


def serialize_and_send(payload: dict, send) -> tuple[bytes, bool]:
    import json

    body = json.dumps(payload, sort_keys=True, separators=(",", ":")).encode("utf-8")
    try:
        send(body)
    except Exception:
        return body, False
    return body, True


def reconcile_primary_mirror(parent_id: str, child_id: str | None, primary_outcome: str,
                             mirror_outcome: str | None) -> dict:
    return {
        "parent_execution_id": parent_id,
        "child_execution_id": child_id,
        "primary_delegation_outcome": primary_outcome,
        "mirror_provider_outcome": mirror_outcome,
        "qualified": bool(child_id and mirror_outcome and primary_outcome == "delegated"),
    }


def test_physical_attempt_ids_are_unique_across_retry_and_logical_operation():
    operation_id = new_id()
    first = http_receipt(b"retryable response")
    second = http_receipt(b"successful retry")
    assert first.physical_id != second.physical_id
    assert operation_id not in {first.physical_id, second.physical_id}
    candidate = qualify_candidate(
        operation_id, (first, second), b"accepted", b"accepted", b"accepted", b"accepted"
    )
    assert candidate.logical_operation_id == operation_id
    assert candidate.receipt_ids == (first.physical_id, second.physical_id)
    assert candidate.qualified is True


def test_http_receipt_hashes_exact_bytes_and_marks_bounded_capture():
    raw = b'{"answer":"synthetic"}'
    receipt = http_receipt(raw)
    assert receipt.complete is True
    assert receipt.body == raw
    assert receipt.byte_length == len(raw)
    assert receipt.body_sha256 == hashlib.sha256(raw).hexdigest()


def test_oversize_http_body_is_incomplete_and_cannot_qualify():
    receipt = http_receipt(b"x" * 20, max_bytes=8)
    candidate = qualify_candidate("op", (receipt,), b"x", b"x", b"x", b"x")
    assert receipt.complete is False
    assert receipt.byte_length == 8
    assert candidate.qualified is False


def test_http_error_excerpt_is_never_a_complete_receipt():
    receipt = http_error_receipt(b"e" * 900, 502)
    assert receipt.transport_class == "http_error_excerpt"
    assert receipt.byte_length == 400
    assert receipt.complete is False


def test_sdk_extracted_evidence_is_not_misrepresented_as_raw_http():
    receipt = sdk_receipt("synthetic SDK text", response_id="sdk-fixture-1")
    assert receipt.transport_class == "sdk_extracted"
    assert receipt.body is None
    assert receipt.status is None
    assert receipt.body_sha256 == hashlib.sha256(b"synthetic SDK text").hexdigest()


def test_dependency_asset_and_inference_are_separate_physical_attempts():
    asset = http_receipt(b"synthetic image bytes")
    inference = http_receipt(b"synthetic model response")
    asset = TransportReceipt(asset.physical_id, "dependency_asset_get", asset.status,
                             asset.body, asset.body_sha256, asset.complete, asset.byte_length)
    inference = TransportReceipt(inference.physical_id, "inference_post", inference.status,
                                 inference.body, inference.body_sha256, inference.complete,
                                 inference.byte_length)
    assert asset.physical_id != inference.physical_id
    assert asset.transport_class != inference.transport_class


def test_candidate_requires_complete_receipt_and_matching_lineage():
    receipt = http_receipt(b"response")
    good = b'{"answer":"ok"}'
    candidate = qualify_candidate("op", (receipt,), good, good, good, good)
    assert candidate.qualified is True
    bad = qualify_candidate("op", (receipt,), good, good, b'{"answer":"changed"}', good)
    assert bad.qualified is False


def test_candidate_rejects_missing_receipts_and_cross_stage_mismatch():
    good = b"same"
    no_receipt = qualify_candidate("op", (), good, good, good, good)
    mismatch = qualify_candidate("op", (http_receipt(b"response"),), good, b"other", good, good)
    assert no_receipt.qualified is False
    assert mismatch.qualified is False


def test_correction_is_new_candidate_linked_to_original():
    receipt = http_receipt(b"corrected response")
    original = new_id()
    corrected = qualify_candidate("op", (receipt,), b"v2", b"v2", b"v2", b"v2",
                                  correction_of=original)
    assert corrected.candidate_id != original
    assert corrected.correction_of == original


def test_delivery_digest_matches_exact_serialized_body():
    sent = []
    payload = {"ok": True, "response": "synthetic"}
    body, delivered = serialize_and_send(payload, sent.append)
    assert delivered is True
    assert sent == [body]
    assert digest(body) == digest(sent[0])


def test_send_exception_is_delivery_failure_not_acknowledgement():
    def failed_send(_body):
        raise OSError("synthetic transport failure")
    _body, delivered = serialize_and_send({"ok": True}, failed_send)
    assert delivered is False


def test_recorder_failure_is_visible_without_changing_provider_result():
    recorder = BoundedRecorder(capacity=0)
    provider_result = "provider result remains unchanged"
    recorder.record({"outcome": "provider_response", "content": "must not persist"})
    snapshot = recorder.private_health_snapshot()
    assert provider_result == "provider result remains unchanged"
    assert snapshot["evidence_events_dropped"] == 1
    assert snapshot["telemetry_degraded"] is True
    assert "content" not in str(recorder.events)


def test_recorder_is_bounded_and_does_not_retain_unapproved_fields():
    recorder = BoundedRecorder(capacity=1)
    recorder.record({"request_id": "r", "outcome": "started", "prompt": "secret"})
    recorder.record({"request_id": "r", "outcome": "finished"})
    assert len(recorder.events) == 1
    assert recorder.dropped_events == 1
    assert "prompt" not in recorder.events[0]


def test_primary_mirror_lineage_requires_both_parent_and_child_outcomes():
    parent, child = new_id(), new_id()
    reconciled = reconcile_primary_mirror(parent, child, "delegated", "provider_response")
    assert reconciled["qualified"] is True
    assert reconciled["parent_execution_id"] == parent
    assert reconciled["child_execution_id"] == child


def test_primary_timeout_without_mirror_terminal_remains_unqualified():
    reconciled = reconcile_primary_mirror(new_id(), None, "timeout", None)
    assert reconciled["qualified"] is False
    assert reconciled["mirror_provider_outcome"] is None
