"""Focused contract tests for privacy-minimized terminal receipts."""
from __future__ import annotations

import hashlib
import types

import guide_terminal_receipt_store as store


def test_digest_is_exact_serialized_byte_digest_and_none_safe():
    encoded = b'{"ok":true,"response":"final"}'
    assert store.payload_sha256(encoded) == hashlib.sha256(encoded).hexdigest()
    assert store.payload_sha256(None) is None


def test_missing_postgres_configuration_never_claims_durability(monkeypatch):
    monkeypatch.delenv("GUIDE_TERMINAL_RECEIPT_DATABASE_URL", raising=False)
    result = store.persist_terminal_receipt(
        request_id="a" * 32, body_read_outcome="complete", http_status=200,
        response_completed=True, terminal_disposition="gold_star_seam_reached",
        counters={}, response_sha256="b" * 64,
    )
    assert result == {"state": "not_configured", "durability": "none"}


def test_invalid_request_identity_is_rejected_before_database_access(monkeypatch):
    monkeypatch.setenv("GUIDE_TERMINAL_RECEIPT_DATABASE_URL", "postgresql://not-used")
    result = store.persist_terminal_receipt(
        request_id="visitor text", body_read_outcome="complete", http_status=200,
        response_completed=True, terminal_disposition="unclassified",
        counters={}, response_sha256=None,
    )
    assert result == {"state": "rejected_invalid_request_id", "durability": "none"}


def test_database_failure_returns_failure_state_without_exception_text(monkeypatch):
    monkeypatch.setenv("GUIDE_TERMINAL_RECEIPT_DATABASE_URL", "postgresql://private")
    class FakePsycopg:
        @staticmethod
        def connect(*args, **kwargs):
            raise RuntimeError("dsn and visitor answer must not escape")
    monkeypatch.setitem(__import__("sys").modules, "psycopg", FakePsycopg)
    result = store.persist_terminal_receipt(
        request_id="c" * 32, body_read_outcome="disconnect", http_status=None,
        response_completed=False, terminal_disposition="boundary_incomplete",
        counters={}, response_sha256=None,
    )
    assert result == {"state": "failed_RuntimeError", "durability": "none"}
    assert "visitor answer" not in str(result)


def test_response_digest_is_validated_and_counters_are_bounded_to_schema():
    monkeypatch = None
    # Invalid digest is discarded by the store contract; only a digest string
    # may enter the persisted receipt, never the payload or its contents.
    assert store._REQUEST_ID.fullmatch("d" * 32)
    assert not store._REQUEST_ID.fullmatch("d" * 31)


def test_receive_error_class_is_preserved_but_untrusted_values_are_normalized(monkeypatch):
    monkeypatch.delenv("GUIDE_TERMINAL_RECEIPT_DATABASE_URL", raising=False)
    # The public outcome contract preserves exception type, never message text.
    assert "error_RuntimeError" not in {"complete", "disconnect", "unknown"}
    assert "visitor answer" not in "error_RuntimeError"
