"""Process-local, privacy-minimized provider transport evidence for R1.

This module deliberately has no persistence, network, environment, or provider
behavior dependencies. Observers are optional and failures are isolated.
"""
from __future__ import annotations

from contextvars import ContextVar
import json
import hashlib
import time
import uuid
from typing import Any, Callable

_CONTEXT: ContextVar[dict[str, Any] | None] = ContextVar(
    "use_provider_evidence_context", default=None
)
_OBSERVER: Callable[[dict[str, Any]], Any] | None = None


def begin_request(request_id: str):
    value = str(request_id or "")
    if len(value) != 32 or any(ch not in "0123456789abcdef" for ch in value):
        raise ValueError("provider evidence request id must be 32 lowercase hex characters")
    return _CONTEXT.set({
        "request_id": value,
        "operation_id": None,
        "operation": None,
        "provider": None,
        "model": None,
    })


def end_request(token) -> None:
    _CONTEXT.reset(token)


def current_request_id() -> str | None:
    state = _CONTEXT.get()
    return state.get("request_id") if isinstance(state, dict) else None


def begin_operation(operation: str, provider: str, model: str):
    previous = _CONTEXT.get()
    state = dict(previous) if isinstance(previous, dict) else {}
    state.update({
        "operation_id": uuid.uuid4().hex,
        "operation": str(operation or "unknown")[:96],
        "provider": str(provider or "unknown")[:48],
        "model": str(model or "unknown")[:128],
    })
    return _CONTEXT.set(state)


def end_operation(token) -> None:
    _CONTEXT.reset(token)


def set_observer(observer) -> None:
    global _OBSERVER
    _OBSERVER = observer if callable(observer) else None


def emit_stdout_receipt(record: dict[str, Any]) -> None:
    """Emit only the fixed, bounded receipt schema to operational stdout."""
    allowed_fields = (
        "transport_id", "request_id", "operation_id", "operation",
        "provider", "model", "status_code", "body_bytes_captured",
        "body_sha256", "body_complete", "outcome", "parse_outcome",
        "elapsed_seconds",
    )
    safe_record = {key: record.get(key) for key in allowed_fields}
    print(
        "USE provider transport receipt: "
        + json.dumps(safe_record, sort_keys=True, separators=(",", ":")),
        flush=True,
    )


def install_stdout_observer() -> None:
    """Install the process-local, privacy-minimized operational observer."""
    set_observer(emit_stdout_receipt)


def record_transport(
    *,
    status_code: int | None,
    body: bytes | None,
    body_complete: bool,
    outcome: str,
    parse_outcome: str = "not_applicable",
    elapsed_seconds: float | None = None,
    transport_kind: str = "http",
    retry_policy: str = "not_applicable",
) -> dict[str, Any]:
    state = _CONTEXT.get()
    raw = body if isinstance(body, bytes) else b""
    record = {
        "transport_id": uuid.uuid4().hex,
        "transport_kind": str(transport_kind or "unknown")[:32],
        "retry_policy": str(retry_policy or "unknown")[:48],
        "request_id": state.get("request_id") if isinstance(state, dict) else None,
        "operation_id": state.get("operation_id") if isinstance(state, dict) else None,
        "operation": state.get("operation") if isinstance(state, dict) else None,
        "provider": state.get("provider") if isinstance(state, dict) else None,
        "model": state.get("model") if isinstance(state, dict) else None,
        "status_code": int(status_code) if status_code is not None else None,
        "body_bytes_captured": len(raw),
        "body_sha256": hashlib.sha256(raw).hexdigest() if body is not None else None,
        "body_complete": bool(body_complete),
        "outcome": str(outcome)[:48],
        "parse_outcome": str(parse_outcome)[:48],
        "elapsed_seconds": (
            round(max(0.0, float(elapsed_seconds)), 6)
            if elapsed_seconds is not None else None
        ),
    }
    observer = _OBSERVER
    if callable(observer):
        try:
            observer(dict(record))
        except Exception:
            pass
    return record
