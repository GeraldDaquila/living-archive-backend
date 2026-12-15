"""Focused contract tests for privacy-minimized terminal receipts."""
from __future__ import annotations

import hashlib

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


def test_request_id_and_digest_contracts():
    assert store._REQUEST_ID.fullmatch("d" * 32)
    assert not store._REQUEST_ID.fullmatch("d" * 31)
    assert store.payload_sha256(b"private response") != "private response"


def test_receive_error_class_is_sanitized_by_store(monkeypatch):
    monkeypatch.delenv("GUIDE_TERMINAL_RECEIPT_DATABASE_URL", raising=False)
    # With no DB configured, no payload or exception detail can be persisted.
    result = store.persist_terminal_receipt(
        request_id="e" * 32, body_read_outcome="error_RuntimeError",
        http_status=None, response_completed=False,
        terminal_disposition="boundary_incomplete", counters={},
        response_sha256=None,
    )
    assert result == {"state": "not_configured", "durability": "none"}


def test_postgres_insert_and_duplicate_receipt_are_verified(monkeypatch):
    monkeypatch.setenv("GUIDE_TERMINAL_RECEIPT_DATABASE_URL", "postgresql://fake")
    saved = {}
    class Cursor:
        def __enter__(self): return self
        def __exit__(self, *args): return False
        def execute(self, query, params=None):
            if query.startswith("INSERT"):
                saved.setdefault(params[0], tuple(params))
            elif query.startswith("SELECT"):
                self.selected = saved.get(params[0])
        def fetchone(self): return self.selected
    class Connection:
        def __enter__(self): return self
        def __exit__(self, *args): return False
        def cursor(self): return Cursor()
    class FakePsycopg:
        @staticmethod
        def connect(*args, **kwargs): return Connection()
    monkeypatch.setitem(__import__("sys").modules, "psycopg", FakePsycopg)
    kwargs = dict(request_id="f" * 32, body_read_outcome="complete",
        http_status=200, response_completed=True,
        terminal_disposition="completed", counters={},
        response_sha256="a" * 64)
    assert store.persist_terminal_receipt(**kwargs)["state"] == "persisted"
    assert store.persist_terminal_receipt(**kwargs)["state"] == "persisted"
    changed = dict(kwargs, response_sha256="b" * 64)
    assert store.persist_terminal_receipt(**changed)["state"] == "idempotency_conflict"



def test_idempotency_conflict_detects_changed_metadata_even_same_digest(monkeypatch):
    monkeypatch.setenv("GUIDE_TERMINAL_RECEIPT_DATABASE_URL", "postgresql://fake")
    saved = {}
    class Cursor:
        def __enter__(self): return self
        def __exit__(self, *args): return False
        def execute(self, query, params=None):
            if query.startswith("INSERT"):
                saved.setdefault(params[0], tuple(params))
            elif query.startswith("SELECT"):
                self.selected = saved.get(params[0])
        def fetchone(self): return self.selected
    class Connection:
        def __enter__(self): return self
        def __exit__(self, *args): return False
        def cursor(self): return Cursor()
    class FakePsycopg:
        @staticmethod
        def connect(*args, **kwargs): return Connection()
    monkeypatch.setitem(__import__("sys").modules, "psycopg", FakePsycopg)
    kwargs = dict(request_id="9" * 32, body_read_outcome="complete",
        http_status=200, response_completed=True,
        terminal_disposition="completed", counters={"provider_attempt_count":1},
        response_sha256="a" * 64)
    assert store.persist_terminal_receipt(**kwargs)["state"] == "persisted"
    replay = dict(kwargs, counters={"provider_attempt_count":2})
    assert store.persist_terminal_receipt(**replay)["state"] == "idempotency_conflict"



def test_receipt_persisted_state_is_returned_after_connection_context_exits(monkeypatch):
    monkeypatch.setenv("GUIDE_TERMINAL_RECEIPT_DATABASE_URL", "postgresql://fake")
    events = []
    saved = None
    class Cursor:
        def __enter__(self): return self
        def __exit__(self, *args): events.append("cursor_exit"); return False
        def execute(self, query, params=None):
            nonlocal saved
            if query.startswith("INSERT"):
                saved = tuple(params)
            elif query.startswith("SELECT"):
                self.selected = saved
        def fetchone(self): return self.selected
    class Connection:
        def __enter__(self): events.append("connection_enter"); return self
        def __exit__(self, *args): events.append("connection_commit_exit"); return False
        def cursor(self): return Cursor()
    class FakePsycopg:
        @staticmethod
        def connect(*args, **kwargs): return Connection()
    monkeypatch.setitem(__import__("sys").modules, "psycopg", FakePsycopg)
    result = store.persist_terminal_receipt(
        request_id="1" * 32, body_read_outcome="complete", http_status=200,
        response_completed=True, terminal_disposition="completed", counters={},
        response_sha256="a" * 64)
    assert result == {"state":"persisted","durability":"postgres"}
    assert events[-1] == "connection_commit_exit"


def test_runtime_receipt_store_does_not_issue_schema_ddl():
    # Schema provisioning is migration-owned; visitor requests must not require
    # CREATE privileges or execute DDL on the hot path.
    import inspect
    source = inspect.getsource(store.persist_terminal_receipt)
    assert "CREATE TABLE" not in source
    assert "cur.execute(_SCHEMA)" not in source


def test_receipt_database_statement_and_lock_waits_are_bounded():
    # A 3s connection timeout alone does not bound server-side lock/query waits.
    # Keep the request-boundary receipt attempt from hanging indefinitely.
    import inspect
    source = inspect.getsource(store.persist_terminal_receipt)
    assert 'connect_timeout=3' in source
    assert 'statement_timeout=2500' in source
    assert 'lock_timeout=1000' in source



def test_receipt_schema_preserves_evidence_availability():
    import inspect
    source = inspect.getsource(store.persist_terminal_receipt)
    assert "classification_evidence_state" in source
    assert "counter_evidence_state" in source
    assert "classification_evidence_state,counter_evidence_state" in source


def test_receipt_evidence_availability_defaults_to_available_for_valid_snapshot():
    import inspect
    source = inspect.getsource(store.persist_terminal_receipt)
    assert 'classification_evidence_state: str = "available"' in source
    assert 'counter_evidence_state: str = "available"' in source
    assert 'classification_evidence_state = _safe_label(classification_evidence_state, "unavailable")' in source
    assert 'counter_evidence_state = _safe_label(counter_evidence_state, "unavailable")' in source
