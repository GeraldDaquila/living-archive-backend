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
    finally:
        # Test-only cleanup of this unique row; never truncate shared table.
        with psycopg.connect(os.environ["GUIDE_TERMINAL_RECEIPT_DATABASE_URL"], connect_timeout=3) as conn:
            with conn.cursor() as cur:
                cur.execute("DELETE FROM guide_request_terminal_receipts WHERE request_id=%s", (request_id,))
