"""Real PostgreSQL persistence/idempotency contract (CI service or opt-in local DB)."""
from __future__ import annotations

import os
import uuid
from concurrent.futures import ThreadPoolExecutor

import pytest

import guide_terminal_receipt_store as store


@pytest.mark.skipif(
    not os.environ.get("GUIDE_TERMINAL_RECEIPT_DATABASE_URL"),
    reason="requires an explicitly configured PostgreSQL receipt test database",
)
def test_postgres_concurrent_same_id_is_idempotent_and_changed_replay_conflicts():
    import psycopg

    request_id = uuid.uuid4().hex
    kwargs = dict(
        request_id=request_id,
        body_read_outcome="complete",
        http_status=200,
        response_completed=True,
        terminal_disposition="completed",
        counters={"composition_attempt_count": 1, "provider_attempt_count": 2},
        response_sha256="a" * 64,
    )
    try:
        # Each worker opens its own transaction/connection. The PK conflict path
        # must serialize concurrent attempts and return the same immutable record.
        with ThreadPoolExecutor(max_workers=8) as pool:
            results = list(pool.map(lambda _: store.persist_terminal_receipt(**kwargs), range(8)))
        assert all(result == {"state": "persisted", "durability": "postgres"} for result in results)

        changed = dict(kwargs, counters={"composition_attempt_count": 1, "provider_attempt_count": 3})
        assert store.persist_terminal_receipt(**changed) == {
            "state": "idempotency_conflict", "durability": "persisted"
        }

        # A second request ID must persist as a separate row without changing
        # the first receipt; this directly exercises cross-request isolation.
        second_request_id = uuid.uuid4().hex
        second_kwargs = dict(kwargs, request_id=second_request_id, response_sha256="b" * 64)
        assert store.persist_terminal_receipt(**second_kwargs) == {
            "state": "persisted", "durability": "postgres"
        }
        with psycopg.connect(os.environ["GUIDE_TERMINAL_RECEIPT_DATABASE_URL"], connect_timeout=3) as conn:
            with conn.cursor() as cur:
                cur.execute(
                    "SELECT COUNT(*) FROM guide_request_terminal_receipts WHERE request_id IN (%s, %s)",
                    (request_id, second_request_id),
                )
                assert cur.fetchone()[0] == 2

        # Replaying the original request remains an exact match, and a changed
        # replay for the second ID conflicts only with that second receipt.
        assert store.persist_terminal_receipt(**kwargs) == {
            "state": "persisted", "durability": "postgres"
        }
        second_changed = dict(second_kwargs, response_sha256="c" * 64)
        assert store.persist_terminal_receipt(**second_changed) == {
            "state": "idempotency_conflict", "durability": "persisted"
        }
    finally:
        # Test-only cleanup of this pair of unique rows; never truncate shared table.
        with psycopg.connect(os.environ["RECEIPT_MIGRATION_DATABASE_URL"], connect_timeout=3) as conn:
            with conn.cursor() as cur:
                cur.execute(
                    "DELETE FROM guide_request_terminal_receipts WHERE request_id IN (%s, %s)",
                    (request_id, locals().get("second_request_id", request_id)),
                )
