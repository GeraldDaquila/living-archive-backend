"""Privacy-minimized durable HTTP terminal receipts.

Receipts are optional unless GUIDE_TERMINAL_RECEIPT_DATABASE_URL is configured.
PostgreSQL is the shared durable store; no visitor query/answer/body is persisted.
A missing store is reported as unavailable, never as a durable success.
"""
from __future__ import annotations

import hashlib
import os
import re
from typing import Any, Mapping

_REQUEST_ID = re.compile(r"^[0-9a-f]{32}$")
# Runtime request path performs DML only. Schema ownership belongs to deployment/migration,
# not the visitor-serving DB role. A missing table fails closed as a receipt-store error.

    request_id TEXT PRIMARY KEY,
    receipt_version INTEGER NOT NULL,
    body_read_outcome TEXT NOT NULL,
    http_status INTEGER,
    response_completed BOOLEAN NOT NULL,
    terminal_disposition TEXT NOT NULL,
    composition_attempt_count INTEGER NOT NULL,
    provider_route_count INTEGER NOT NULL,
    provider_attempt_count INTEGER NOT NULL,
    provider_success_count INTEGER NOT NULL,
    provider_failure_count INTEGER NOT NULL,
    provider_admission_denied_count INTEGER NOT NULL,
    provider_terminal_state TEXT NOT NULL,
    response_sha256 TEXT,
    receipt_state TEXT NOT NULL,

def payload_sha256(encoded_payload: bytes | None) -> str | None:
    """Return the exact serialized final response digest; never retain its bytes."""
    if not isinstance(encoded_payload, bytes):
        return None
    return hashlib.sha256(encoded_payload).hexdigest()

def _safe_nonnegative_int(value: Any) -> int:
    """Bound untrusted/internal counter values to a safe integer domain."""
    try:
        parsed = int(value)
    except (TypeError, ValueError, OverflowError):
        return 0
    return min(max(parsed, 0), 2_147_483_647)


def _safe_label(value: Any, fallback: str, limit: int = 96) -> str:
    """Persist only bounded simple labels, never arbitrary structured content."""
    if not isinstance(value, str):
        return fallback
    value = value.strip()
    if not value or len(value) > limit or not re.fullmatch(r"[A-Za-z0-9_.:-]+", value):
        return fallback
    return value


def persist_terminal_receipt(*, request_id: str, body_read_outcome: str,
        http_status: int | None, response_completed: bool,
        terminal_disposition: str, counters: Mapping[str, Any],
        response_sha256: str | None) -> dict[str, str]:
    """Write an idempotent terminal receipt to configured shared PostgreSQL."""
    dsn = os.environ.get("GUIDE_TERMINAL_RECEIPT_DATABASE_URL", "").strip()
    if not dsn:
        return {"state": "not_configured", "durability": "none"}
    if not isinstance(request_id, str) or not _REQUEST_ID.fullmatch(request_id):
        return {"state": "rejected_invalid_request_id", "durability": "none"}
    if body_read_outcome not in {"complete", "disconnect", "unknown", "too_large"} and not (
        isinstance(body_read_outcome, str) and body_read_outcome.startswith("error_")
        and body_read_outcome[6:].isalnum()
    ):
        body_read_outcome = "unknown"
    if response_sha256 is not None and not re.fullmatch(r"[0-9a-f]{64}", response_sha256):
        response_sha256 = None
    if not isinstance(http_status, int) or not 100 <= http_status <= 599:
        http_status = None
    terminal_disposition = _safe_label(terminal_disposition, "unclassified")
    if not isinstance(counters, Mapping):
        counters = {}
    values = (
        request_id, 1, body_read_outcome, http_status, bool(response_completed),
        terminal_disposition,
        _safe_nonnegative_int(counters.get("composition_attempt_count")),
        _safe_nonnegative_int(counters.get("provider_route_count")),
        _safe_nonnegative_int(counters.get("provider_attempt_count")),
        _safe_nonnegative_int(counters.get("provider_success_count")),
        _safe_nonnegative_int(counters.get("provider_failure_count")),
        _safe_nonnegative_int(counters.get("provider_admission_denied_count")),
        _safe_label(counters.get("provider_terminal_state"), "not_observed"),
        response_sha256,
        "completed" if response_completed else "boundary_incomplete",
    )
    try:
        import psycopg
        with psycopg.connect(
            dsn,
            connect_timeout=3,
            # Bound server-side work too: connect_timeout alone does not stop a
            # receipt INSERT/SELECT from waiting indefinitely on locks or a slow DB.
            options="-c statement_timeout=2500 -c lock_timeout=1000",
        ) as conn:
            with conn.cursor() as cur:
                # No DDL on the hot request path: runtime credential should be
                # least-privilege and migration-managed. Missing schema is explicit
                # failure, never silently provisioned by a visitor request.
                cur.execute(
                    """INSERT INTO guide_request_terminal_receipts
                    (request_id,receipt_version,body_read_outcome,http_status,response_completed,
                     terminal_disposition,composition_attempt_count,provider_route_count,
                     provider_attempt_count,provider_success_count,provider_failure_count,
                     provider_admission_denied_count,provider_terminal_state,response_sha256,receipt_state)
                    VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)
                    ON CONFLICT (request_id) DO NOTHING""", values)
                cur.execute(
                    """SELECT request_id,receipt_version,body_read_outcome,http_status,response_completed,
                              terminal_disposition,composition_attempt_count,provider_route_count,
                              provider_attempt_count,provider_success_count,provider_failure_count,
                              provider_admission_denied_count,provider_terminal_state,response_sha256,receipt_state
                       FROM guide_request_terminal_receipts WHERE request_id=%s""",
                    (request_id,))
                existing = cur.fetchone()
                if not existing:
                    return {"state": "write_unconfirmed", "durability": "unknown"}
                # Compare every immutable receipt field. Matching only status/digest
                # would silently accept a replay with altered body outcome/counters.
                if tuple(existing) != values:
                    return {"state": "idempotency_conflict", "durability": "persisted"}
        # psycopg connection context commits on clean exit; report durable success
        # only after the transaction has completed successfully.
        return {"state": "persisted", "durability": "postgres"}
    except Exception as exc:
        # Exception text can contain DSN or SQL details: expose type only.
        return {"state": "failed_" + type(exc).__name__, "durability": "none"}
