from __future__ import annotations

import os
import uuid
from pathlib import Path

import psycopg
import pytest
from psycopg import errors


DATABASE_URL = os.getenv("TEST_DATABASE_URL")
LEGACY_DATABASE_URL = os.getenv("LEGACY_TEST_DATABASE_URL")
WORKER_DATABASE_URL = os.getenv("WORKER_TEST_DATABASE_URL")
pytestmark = pytest.mark.skipif(not DATABASE_URL, reason="TEST_DATABASE_URL is required")


@pytest.fixture(scope="session")
def database():
    assert DATABASE_URL
    with psycopg.connect(DATABASE_URL, autocommit=True) as connection:
        migration_dir = Path(__file__).resolve().parents[1] / "migrations"
        for migration_path in sorted(migration_dir.glob("*.sql")):
            connection.execute(migration_path.read_text(encoding="utf-8"), prepare=False)
        yield connection


@pytest.fixture(scope="session")
def legacy_database():
    if not LEGACY_DATABASE_URL:
        pytest.skip("LEGACY_TEST_DATABASE_URL is required")
    with psycopg.connect(LEGACY_DATABASE_URL, autocommit=True) as connection:
        migration_dir = Path(__file__).resolve().parents[1] / "migrations"
        for migration_name in (
            "0001_gold_star_adjudication_ledger.sql",
            "0002_gold_star_queue_operations.sql",
        ):
            migration_path = migration_dir / migration_name
            connection.execute(migration_path.read_text(encoding="utf-8"), prepare=False)
        yield connection


def _insert_job(connection, *, state="queued", candidate_ids=None, request_id=None):
    job_id = uuid.uuid4()
    connection.execute(
        """
        INSERT INTO gold_star_adjudication_jobs (
            job_id, request_id, attempt_ordinal, candidate_set_fingerprint,
            candidate_ids, delivered_answer_provenance, composition_state,
            adjudication_state
        ) VALUES (%s, %s, 1, %s, %s, 'provider_composition',
                  'provider_candidate_delivered', %s)
        """,
        (
            job_id,
            request_id or uuid.uuid4().hex,
            "a" * 64,
            candidate_ids or ["lesson-a", "lesson-b"],
            state,
        ),
    )
    # New-schema queue tests must opt into reconstructable evidence explicitly.
    # Legacy-schema tests remain unchanged because migration 0004 is not applied there.
    has_evidence_column = connection.execute(
        """
        SELECT EXISTS (
            SELECT 1
            FROM information_schema.columns
            WHERE table_schema = current_schema()
              AND table_name = 'gold_star_adjudication_jobs'
              AND column_name = 'evidence_reference_kind'
        )
        """
    ).fetchone()[0]
    if has_evidence_column:
        connection.execute(
            """
            UPDATE gold_star_adjudication_jobs
            SET evidence_reference_kind = 'provider_delivered'
            WHERE job_id = %s
            """,
            (job_id,),
        )
    return job_id


def test_migration_creates_all_four_bounded_ledger_tables(legacy_database):
    rows = legacy_database.execute(
        """
        SELECT table_name
        FROM information_schema.tables
        WHERE table_schema = current_schema()
          AND table_name IN (
            'gold_star_adjudication_jobs',
            'gold_star_adjudication_results',
            'provider_capacity_reservations',
            'gold_star_adjudication_events'
          )
        """
    ).fetchall()
    assert {row[0] for row in rows} == {
        "gold_star_adjudication_jobs",
        "gold_star_adjudication_results",
        "provider_capacity_reservations",
        "gold_star_adjudication_events",
    }


def test_enqueue_idempotency_is_enforced_by_database(legacy_database):
    request_id = uuid.uuid4().hex
    _insert_job(legacy_database, request_id=request_id)
    with pytest.raises(errors.UniqueViolation):
        _insert_job(legacy_database, request_id=request_id)


def test_candidate_bound_is_enforced(legacy_database):
    with pytest.raises(errors.CheckViolation):
        _insert_job(legacy_database, candidate_ids=["a", "b", "c", "d", "e"])


def test_claimed_job_requires_complete_lease_metadata(legacy_database):
    with pytest.raises(errors.CheckViolation):
        _insert_job(legacy_database, state="claimed")


def test_completed_terminal_job_requires_completion_timestamp(legacy_database):
    with pytest.raises(errors.CheckViolation):
        _insert_job(legacy_database, state="adjudicated_rejected")


def test_result_records_are_append_only(legacy_database):
    job_id = _insert_job(legacy_database)
    result_id = uuid.uuid4()
    legacy_database.execute(
        """
        INSERT INTO gold_star_adjudication_results (
            result_id, job_id, result_version, selected_candidate_ids,
            adjudicator_provider, adjudicator_model
        ) VALUES (%s, %s, 'v1', ARRAY['lesson-a'], 'provider-a', 'model-a')
        """,
        (result_id, job_id),
    )
    with pytest.raises(errors.RaiseException, match="gold_star_ledger_append_only"):
        legacy_database.execute(
            "UPDATE gold_star_adjudication_results SET insufficient_evidence = TRUE WHERE result_id = %s",
            (result_id,),
        )


def test_event_records_are_append_only(legacy_database):
    job_id = _insert_job(legacy_database)
    event_id = uuid.uuid4()
    legacy_database.execute(
        """
        INSERT INTO gold_star_adjudication_events (
            event_id, job_id, previous_state, new_state, reason_code
        ) VALUES (%s, %s, NULL, 'queued', 'job_enqueued')
        """,
        (event_id, job_id),
    )
    with pytest.raises(errors.RaiseException, match="gold_star_ledger_append_only"):
        legacy_database.execute(
            "DELETE FROM gold_star_adjudication_events WHERE event_id = %s",
            (event_id,),
        )


def test_claim_function_claims_only_bounded_queued_jobs(legacy_database):
    _insert_job(legacy_database)
    worker_id = uuid.uuid4()
    rows = legacy_database.execute(
        "SELECT job_id, adjudication_state, attempt_count, worker_id "
        "FROM claim_gold_star_adjudication_jobs(%s, 1, 30)",
        (worker_id,),
    ).fetchall()
    assert len(rows) == 1
    assert rows[0][1] == "claimed"
    assert rows[0][2] == 1
    assert rows[0][3] == worker_id


def test_claim_function_rejects_unbounded_worker_parameters(legacy_database):
    with pytest.raises(errors.RaiseException, match="claim_limit_out_of_range"):
        legacy_database.execute(
            "SELECT * FROM claim_gold_star_adjudication_jobs(%s, 99, 30)",
            (uuid.uuid4(),),
        )
    with pytest.raises(errors.RaiseException, match="lease_seconds_out_of_range"):
        legacy_database.execute(
            "SELECT * FROM claim_gold_star_adjudication_jobs(%s, 1, 1)",
            (uuid.uuid4(),),
        )
    with pytest.raises(errors.RaiseException, match="claim_limit_out_of_range"):
        legacy_database.execute(
            "SELECT * FROM claim_gold_star_adjudication_jobs(%s, NULL, 30)",
            (uuid.uuid4(),),
        )


def test_two_concurrent_workers_never_claim_the_same_job(legacy_database):
    from concurrent.futures import ThreadPoolExecutor
    from threading import Barrier

    _insert_job(legacy_database)
    _insert_job(legacy_database)
    barrier = Barrier(2)

    def claim(worker_id):
        with psycopg.connect(LEGACY_DATABASE_URL) as connection:
            barrier.wait(timeout=10)
            return connection.execute(
                "SELECT job_id FROM claim_gold_star_adjudication_jobs(%s, 1, 60)",
                (worker_id,),
            ).fetchone()[0]

    worker_ids = [uuid.uuid4(), uuid.uuid4()]
    with ThreadPoolExecutor(max_workers=2) as pool:
        claimed = list(pool.map(claim, worker_ids))
    assert len(set(claimed)) == 2


def test_expired_lease_is_requeued_and_event_is_recorded(legacy_database):
    job_id = _insert_job(legacy_database)
    worker_id = uuid.uuid4()
    legacy_database.execute(
        """
        UPDATE gold_star_adjudication_jobs
        SET adjudication_state = 'claimed', attempt_count = 1,
            claimed_at = now() - interval '2 minutes',
            lease_expires_at = now() - interval '1 minute',
            worker_id = %s
        WHERE job_id = %s
        """,
        (worker_id, job_id),
    )
    recovered = legacy_database.execute(
        "SELECT recover_expired_gold_star_adjudication_leases()"
    ).fetchone()[0]
    assert recovered == 1
    row = legacy_database.execute(
        "SELECT adjudication_state, claimed_at, lease_expires_at, worker_id, "
        "completed_at, last_error_class "
        "FROM gold_star_adjudication_jobs WHERE job_id = %s",
        (job_id,),
    ).fetchone()
    assert row == ("queued", None, None, None, None, "timeout")
    event = legacy_database.execute(
        "SELECT previous_state, new_state, reason_code, worker_token "
        "FROM gold_star_adjudication_events WHERE job_id = %s "
        "ORDER BY occurred_at DESC LIMIT 1",
        (job_id,),
    ).fetchone()
    assert event == ("claimed", "queued", "lease_expired_requeued", worker_id)


def test_third_expired_lease_becomes_terminal_retry_exhausted(legacy_database):
    job_id = _insert_job(legacy_database)
    legacy_database.execute(
        """
        UPDATE gold_star_adjudication_jobs
        SET adjudication_state = 'claimed', attempt_count = 3,
            claimed_at = now() - interval '2 minutes',
            lease_expires_at = now() - interval '1 minute',
            worker_id = %s
        WHERE job_id = %s
        """,
        (uuid.uuid4(), job_id),
    )
    recovered = legacy_database.execute(
        "SELECT recover_expired_gold_star_adjudication_leases()"
    ).fetchone()[0]
    assert recovered == 1
    row = legacy_database.execute(
        "SELECT adjudication_state, completed_at, worker_id "
        "FROM gold_star_adjudication_jobs WHERE job_id = %s",
        (job_id,),
    ).fetchone()
    assert row[0] == "retry_exhausted"
    assert row[1] is not None
    assert row[2] is None



def _enqueue_job(connection, *, request_id=None, candidate_ids=None, fingerprint=None, provenance='provider_composition', composition_state='provider_candidate_delivered'):
    return connection.execute(
        """
        SELECT enqueue_gold_star_adjudication_job(
            %s::uuid, %s::char(32), 1::smallint,
            %s::char(64), %s::text[], %s::text, %s::text
        )
        """,
        (
            uuid.uuid4(),
            request_id or uuid.uuid4().hex,
            fingerprint or "b" * 64,
            candidate_ids or ["lesson-x", "lesson-y"],
            provenance,
            composition_state,
        ),
    ).fetchone()[0]


def test_enqueue_is_idempotent_and_records_one_event(legacy_database):
    request_id = uuid.uuid4().hex
    first = _enqueue_job(legacy_database, request_id=request_id)
    second = _enqueue_job(legacy_database, request_id=request_id)
    assert first == second
    count = legacy_database.execute(
        "SELECT count(*) FROM gold_star_adjudication_events "
        "WHERE job_id = %s AND reason_code = 'job_enqueued'",
        (first,),
    ).fetchone()[0]
    assert count == 1


def test_enqueue_rejects_reuse_of_idempotency_key_with_different_payload(legacy_database):
    request_id = uuid.uuid4().hex
    _enqueue_job(legacy_database, request_id=request_id)
    with pytest.raises(errors.RaiseException, match="idempotency_key_payload_conflict"):
        _enqueue_job(
            legacy_database,
            request_id=request_id,
            candidate_ids=["different-lesson"],
            fingerprint="c" * 64,
        )



def _mark_job_claimed(connection, job_id, worker_id):
    connection.execute(
        """
        UPDATE gold_star_adjudication_jobs
        SET adjudication_state = 'claimed', attempt_count = 1,
            claimed_at = now(), lease_expires_at = now() + interval '1 minute',
            worker_id = %s
        WHERE job_id = %s
        """,
        (worker_id, job_id),
    )


def test_completion_atomically_records_result_and_clears_lease(legacy_database):
    job_id = _insert_job(legacy_database)
    worker_id = uuid.uuid4()
    _mark_job_claimed(legacy_database, job_id, worker_id)
    result_id = uuid.uuid4()
    completed = legacy_database.execute(
        """
        SELECT complete_gold_star_adjudication_job(
            %s::uuid, %s::uuid, %s::uuid, 'v1'::text,
            'adjudicated_selected'::text,
            %s::text[], '{}'::text[], '{}'::text[], '{}'::jsonb,
            '{}'::text[], '{}'::text[], ARRAY['evidence-1']::text[],
            FALSE, 'test-provider'::text, 'test-model'::text
        )
        """,
        (job_id, worker_id, result_id, ["lesson-a"]),
    ).fetchone()[0]
    assert completed is True
    job = legacy_database.execute(
        "SELECT adjudication_state, completed_at, claimed_at, "
        "lease_expires_at, worker_id FROM gold_star_adjudication_jobs "
        "WHERE job_id = %s",
        (job_id,),
    ).fetchone()
    assert job[0] == "adjudicated_selected"
    assert job[1] is not None
    assert job[2:] == (None, None, None)
    result = legacy_database.execute(
        "SELECT selected_candidate_ids, evidence_refs, adjudicator_provider "
        "FROM gold_star_adjudication_results WHERE result_id = %s",
        (result_id,),
    ).fetchone()
    assert result == (["lesson-a"], ["evidence-1"], "test-provider")
    event = legacy_database.execute(
        "SELECT previous_state, new_state, reason_code "
        "FROM gold_star_adjudication_events WHERE job_id = %s "
        "ORDER BY occurred_at DESC LIMIT 1",
        (job_id,),
    ).fetchone()
    assert event == ("claimed", "adjudicated_selected", "adjudicated_selected")


def test_completion_rejects_candidate_outside_claimed_job(legacy_database):
    job_id = _insert_job(legacy_database)
    worker_id = uuid.uuid4()
    _mark_job_claimed(legacy_database, job_id, worker_id)
    with pytest.raises(errors.RaiseException, match="adjudication_candidate_not_in_job"):
        legacy_database.execute(
            """
            SELECT complete_gold_star_adjudication_job(
                %s::uuid, %s::uuid, %s::uuid, 'v1'::text,
                'adjudicated_selected'::text,
                ARRAY['not-a-candidate']::text[], '{}'::text[], '{}'::text[],
                '{}'::jsonb, '{}'::text[], '{}'::text[], '{}'::text[],
                FALSE, 'test-provider'::text, 'test-model'::text
            )
            """,
            (job_id, worker_id, uuid.uuid4()),
        )
    state = legacy_database.execute(
        "SELECT adjudication_state FROM gold_star_adjudication_jobs WHERE job_id = %s",
        (job_id,),
    ).fetchone()[0]
    assert state == "claimed"


def test_completion_rejects_non_owner_and_duplicate_completion(legacy_database):
    job_id = _insert_job(legacy_database)
    worker_id = uuid.uuid4()
    _mark_job_claimed(legacy_database, job_id, worker_id)
    with pytest.raises(errors.RaiseException, match="job_lease_not_owned"):
        legacy_database.execute(
            """
            SELECT complete_gold_star_adjudication_job(
                %s::uuid, %s::uuid, %s::uuid, 'v1'::text,
                'adjudicated_rejected'::text,
                '{}'::text[], ARRAY['lesson-a']::text[], '{}'::text[],
                '{}'::jsonb, '{}'::text[], '{}'::text[], '{}'::text[],
                FALSE, 'test-provider'::text, 'test-model'::text
            )
            """,
            (job_id, uuid.uuid4(), uuid.uuid4()),
        )
    legacy_database.execute(
        """
        SELECT complete_gold_star_adjudication_job(
            %s::uuid, %s::uuid, %s::uuid, 'v1'::text,
            'adjudicated_rejected'::text,
            '{}'::text[], ARRAY['lesson-a']::text[], '{}'::text[],
            '{}'::jsonb, '{}'::text[], '{}'::text[], '{}'::text[],
            FALSE, 'test-provider'::text, 'test-model'::text
        )
        """,
        (job_id, worker_id, uuid.uuid4()),
    )
    with pytest.raises(errors.RaiseException, match="job_lease_not_owned"):
        legacy_database.execute(
            """
            SELECT complete_gold_star_adjudication_job(
                %s::uuid, %s::uuid, %s::uuid, 'v2'::text,
                'adjudicated_rejected'::text,
                '{}'::text[], ARRAY['lesson-a']::text[], '{}'::text[],
                '{}'::jsonb, '{}'::text[], '{}'::text[], '{}'::text[],
                FALSE, 'test-provider'::text, 'test-model'::text
            )
            """,
            (job_id, worker_id, uuid.uuid4()),
        )



def test_enqueue_rejects_provenance_change_on_idempotent_retry(legacy_database):
    request_id = uuid.uuid4().hex
    _enqueue_job(legacy_database, request_id=request_id)
    with pytest.raises(errors.RaiseException, match="idempotency_key_payload_conflict"):
        _enqueue_job(
            legacy_database,
            request_id=request_id,
            provenance="deterministic_recovery",
            composition_state="deterministic_or_unresolved_replacement",
        )



def _reserve_capacity(connection, reservation_id, operation_class, tokens, maximum):
    return connection.execute(
        """
        SELECT reserve_provider_capacity(
            %s::uuid, %s::text, %s::integer, %s::integer, 120::integer
        )
        """,
        (reservation_id, operation_class, tokens, maximum),
    ).fetchone()[0]


def test_capacity_reservation_is_idempotent_and_finalizable(legacy_database):
    reservation_id = uuid.uuid4()
    assert _reserve_capacity(legacy_database, reservation_id, "visitor_response", 30, 100)
    assert _reserve_capacity(legacy_database, reservation_id, "visitor_response", 30, 100)
    count = legacy_database.execute(
        "SELECT count(*) FROM provider_capacity_reservations WHERE reservation_id = %s",
        (reservation_id,),
    ).fetchone()[0]
    assert count == 1
    assert legacy_database.execute(
        "SELECT finalize_provider_capacity_reservation(%s, 'consumed')",
        (reservation_id,),
    ).fetchone()[0] is True
    assert legacy_database.execute(
        "SELECT finalize_provider_capacity_reservation(%s, 'consumed')",
        (reservation_id,),
    ).fetchone()[0] is True


def test_capacity_is_shared_between_visitor_and_adjudication_work(legacy_database):
    visitor_reservation = uuid.uuid4()
    adjudication_reservation = uuid.uuid4()
    assert _reserve_capacity(legacy_database, visitor_reservation, "visitor_response", 60, 100)
    assert not _reserve_capacity(
        legacy_database, adjudication_reservation, "gold_star_adjudication", 50, 100
    )
    assert legacy_database.execute(
        "SELECT finalize_provider_capacity_reservation(%s, 'released')",
        (visitor_reservation,),
    ).fetchone()[0] is True
    assert _reserve_capacity(
        legacy_database, adjudication_reservation, "gold_star_adjudication", 50, 100
    )
    legacy_database.execute(
        "SELECT finalize_provider_capacity_reservation(%s, 'released')",
        (adjudication_reservation,),
    )


def test_concurrent_capacity_reservations_cannot_exceed_shared_limit(legacy_database):
    from concurrent.futures import ThreadPoolExecutor
    from threading import Barrier

    barrier = Barrier(2)
    reservations = [
        (uuid.uuid4(), "visitor_response"),
        (uuid.uuid4(), "gold_star_adjudication"),
    ]

    def reserve(item):
        reservation_id, operation_class = item
        with psycopg.connect(LEGACY_DATABASE_URL) as connection:
            barrier.wait(timeout=10)
            return connection.execute(
                """
                SELECT reserve_provider_capacity(
                    %s::uuid, %s::text, 60::integer, 100::integer, 120::integer
                )
                """,
                (reservation_id, operation_class),
            ).fetchone()[0]

    with ThreadPoolExecutor(max_workers=2) as pool:
        outcomes = list(pool.map(reserve, reservations))
    assert outcomes.count(True) == 1
    assert outcomes.count(False) == 1

    for reservation_id, _ in reservations:
        legacy_database.execute(
            "SELECT finalize_provider_capacity_reservation(%s, 'released') "
            "WHERE EXISTS (SELECT 1 FROM provider_capacity_reservations WHERE reservation_id = %s)",
            (reservation_id, reservation_id),
        )


def test_capacity_reservation_rejects_conflicting_id_reuse(legacy_database):
    reservation_id = uuid.uuid4()
    assert _reserve_capacity(legacy_database, reservation_id, "visitor_response", 20, 100)
    with pytest.raises(errors.RaiseException, match="reservation_id_payload_conflict"):
        _reserve_capacity(legacy_database, reservation_id, "visitor_response", 21, 100)
    legacy_database.execute(
        "SELECT finalize_provider_capacity_reservation(%s, 'released')",
        (reservation_id,),
    )


def _claim_v2_as_worker(connection, job_id=None):
    if job_id is not None:
        # Isolate this claim from queued fixtures left by earlier contract tests.
        connection.execute(
            """
            UPDATE public.gold_star_adjudication_jobs
            SET available_at = clock_timestamp() + interval '1 day'
            WHERE adjudication_state = 'queued' AND job_id <> %s
            """,
            (job_id,),
        )
        connection.execute(
            """
            UPDATE public.gold_star_adjudication_jobs
            SET available_at = clock_timestamp()
            WHERE job_id = %s AND adjudication_state = 'queued'
            """,
            (job_id,),
        )
    connection.execute("SET ROLE gold_star_worker")
    try:
        row = connection.execute(
            "SELECT job_id, claim_token, evidence_reference_kind, deterministic_plan_id, "
            "deterministic_plan_version, deterministic_evidence_span_ids, "
            "deterministic_contribution_retained "
            "FROM public.claim_gold_star_adjudication_jobs_v2(1, 60)"
        ).fetchone()
        return row
    finally:
        connection.execute("RESET ROLE")


def test_worker_role_has_no_direct_table_access(database):
    rows = database.execute(
        """
        SELECT table_name,
               has_table_privilege('gold_star_worker',
                   format('public.%I', table_name), 'SELECT'),
               has_table_privilege('gold_star_worker',
                   format('public.%I', table_name), 'INSERT'),
               has_table_privilege('gold_star_worker',
                   format('public.%I', table_name), 'UPDATE'),
               has_table_privilege('gold_star_worker',
                   format('public.%I', table_name), 'DELETE')
        FROM (VALUES
            ('gold_star_adjudication_jobs'),
            ('gold_star_adjudication_results'),
            ('provider_capacity_reservations'),
            ('gold_star_adjudication_events')
        ) AS tables(table_name)
        """
    ).fetchall()
    assert len(rows) == 4
    assert all(not any(row[1:]) for row in rows)


def test_worker_role_can_execute_only_capability_queue_functions(database):
    allowed = database.execute(
        """
        SELECT
            has_function_privilege(
                'gold_star_worker',
                'public.claim_gold_star_adjudication_jobs_v2(integer,integer)',
                'EXECUTE'
            ),
            has_function_privilege(
                'gold_star_worker',
                'public.complete_gold_star_adjudication_job_v2(uuid,text,uuid,text,text,text[],text[],text[],jsonb,text[],text[],text[],boolean,text,text)',
                'EXECUTE'
            )
        """
    ).fetchone()
    assert allowed == (True, True)

    denied = database.execute(
        """
        SELECT
            has_function_privilege(
                'gold_star_worker',
                'public.enqueue_gold_star_adjudication_job(uuid,character,smallint,character,text[],text,text)',
                'EXECUTE'
            ),
            has_function_privilege(
                'gold_star_worker',
                'public.claim_gold_star_adjudication_jobs(uuid,integer,integer)',
                'EXECUTE'
            ),
            has_function_privilege(
                'gold_star_worker',
                'public.complete_gold_star_adjudication_job(uuid,uuid,uuid,text,text,text[],text[],text[],jsonb,text[],text[],text[],boolean,text,text)',
                'EXECUTE'
            ),
            has_function_privilege(
                'gold_star_worker',
                'public.recover_expired_gold_star_adjudication_leases()',
                'EXECUTE'
            )
        """
    ).fetchone()
    assert denied == (False, False, False, False)


def test_worker_role_cannot_call_legacy_caller_asserted_claim(database):
    database.execute("SET ROLE gold_star_worker")
    try:
        with pytest.raises(errors.InsufficientPrivilege):
            database.execute(
                "SELECT * FROM public.claim_gold_star_adjudication_jobs(%s, 1, 60)",
                (uuid.uuid4(),),
            ).fetchall()
    finally:
        database.execute("RESET ROLE")


def test_v2_claim_returns_random_capability_and_stores_only_hash(database):
    job_id = _insert_job(database)
    row = _claim_v2_as_worker(database, job_id)
    assert row is not None
    assert row[0] == job_id
    token = row[1]
    assert isinstance(token, str) and len(token) == 64
    stored_hash = database.execute(
        "SELECT claim_token_hash FROM public.gold_star_adjudication_jobs WHERE job_id = %s",
        (job_id,),
    ).fetchone()[0]
    assert stored_hash is not None
    assert bytes(stored_hash) != token.encode("utf-8")
    matches = database.execute(
        "SELECT public.digest(convert_to(%s, 'UTF8'), 'sha256') = %s",
        (token, stored_hash),
    ).fetchone()[0]
    assert matches is True


def test_v2_completion_rejects_forged_claim_token(database):
    job_id = _insert_job(database)
    row = _claim_v2_as_worker(database, job_id)
    assert row is not None
    database.execute("SET ROLE gold_star_worker")
    try:
        with pytest.raises(errors.RaiseException, match="job_lease_not_owned"):
            database.execute(
                """
                SELECT public.complete_gold_star_adjudication_job_v2(
                    %s, %s, %s, 'v1', 'adjudicated_selected', ARRAY['lesson-a']
                )
                """,
                (job_id, "0" * 64, uuid.uuid4()),
            )
    finally:
        database.execute("RESET ROLE")


def test_v2_completion_rejects_expired_lease(database):
    job_id = _insert_job(database)
    row = _claim_v2_as_worker(database, job_id)
    assert row is not None
    token = row[1]
    database.execute(
        """
        UPDATE public.gold_star_adjudication_jobs
        SET lease_expires_at = clock_timestamp() - interval '1 second'
        WHERE job_id = %s
        """,
        (job_id,),
    )
    database.execute("SET ROLE gold_star_worker")
    try:
        with pytest.raises(errors.RaiseException, match="job_lease_not_owned"):
            database.execute(
                """
                SELECT public.complete_gold_star_adjudication_job_v2(
                    %s, %s, %s, 'v1', 'adjudicated_selected', ARRAY['lesson-a']
                )
                """,
                (job_id, token, uuid.uuid4()),
            )
    finally:
        database.execute("RESET ROLE")


def test_recovery_invalidates_old_claim_capability(database):
    job_id = _insert_job(database)
    first_claim = _claim_v2_as_worker(database, job_id)
    assert first_claim is not None
    old_token = first_claim[1]
    database.execute(
        """
        UPDATE public.gold_star_adjudication_jobs
        SET lease_expires_at = clock_timestamp() - interval '1 second'
        WHERE job_id = %s
        """,
        (job_id,),
    )
    assert database.execute(
        "SELECT public.recover_expired_gold_star_adjudication_leases()"
    ).fetchone()[0] == 1
    # Recovery applies bounded backoff; advance this isolated test job to readiness.
    database.execute(
        """
        UPDATE public.gold_star_adjudication_jobs
        SET available_at = clock_timestamp()
        WHERE job_id = %s
        """,
        (job_id,),
    )
    second_claim = _claim_v2_as_worker(database, job_id)
    assert second_claim is not None
    new_token = second_claim[1]
    assert new_token != old_token
    database.execute("SET ROLE gold_star_worker")
    try:
        with pytest.raises(errors.RaiseException, match="job_lease_not_owned"):
            database.execute(
                """
                SELECT public.complete_gold_star_adjudication_job_v2(
                    %s, %s, %s, 'v1', 'adjudicated_selected', ARRAY['lesson-a']
                )
                """,
                (job_id, old_token, uuid.uuid4()),
            )
    finally:
        database.execute("RESET ROLE")


def test_v2_completion_accepts_current_unexpired_capability(database):
    job_id = _insert_job(database)
    row = _claim_v2_as_worker(database, job_id)
    assert row is not None
    token = row[1]
    database.execute("SET ROLE gold_star_worker")
    try:
        completed = database.execute(
            """
            SELECT public.complete_gold_star_adjudication_job_v2(
                %s, %s, %s, 'v1', 'adjudicated_selected', ARRAY['lesson-a']
            )
            """,
            (job_id, token, uuid.uuid4()),
        ).fetchone()[0]
        assert completed is True
    finally:
        database.execute("RESET ROLE")
    state, token_hash = database.execute(
        """
        SELECT adjudication_state, claim_token_hash
        FROM public.gold_star_adjudication_jobs WHERE job_id = %s
        """,
        (job_id,),
    ).fetchone()
    assert state == "adjudicated_selected"
    assert token_hash is None


def test_security_definer_functions_use_non_superuser_no_login_owner(database):
    rows = database.execute(
        """
        SELECT p.proname, p.prosecdef, p.proconfig,
               r.rolcanlogin, r.rolsuper, r.rolcreatedb,
               r.rolcreaterole, r.rolbypassrls
        FROM pg_catalog.pg_proc AS p
        JOIN pg_catalog.pg_namespace AS n ON n.oid = p.pronamespace
        JOIN pg_catalog.pg_roles AS r ON r.oid = p.proowner
        WHERE n.nspname = 'public'
          AND p.proname IN (
              'recover_expired_gold_star_adjudication_leases',
              'claim_gold_star_adjudication_jobs_v2',
              'complete_gold_star_adjudication_job_v2'
          )
        """
    ).fetchall()
    assert len(rows) == 3
    for _name, is_security_definer, config, can_login, is_superuser, can_createdb, can_createrole, bypass_rls in rows:
        assert is_security_definer is True
        assert config is not None and "search_path=pg_catalog" in config
        assert can_login is False
        assert is_superuser is False
        assert can_createdb is False
        assert can_createrole is False
        assert bypass_rls is False


def test_claim_token_hash_must_match_claimed_state(database):
    job_id = _insert_job(database)
    with pytest.raises(errors.CheckViolation):
        database.execute(
            """
            UPDATE public.gold_star_adjudication_jobs
            SET adjudication_state = 'claimed',
                claimed_at = now(),
                lease_expires_at = now() + interval '1 minute',
                worker_id = %s
            WHERE job_id = %s
            """,
            (uuid.uuid4(), job_id),
        )


def test_non_superuser_runtime_login_must_explicitly_assume_worker_role(database):
    if not WORKER_DATABASE_URL:
        pytest.skip("WORKER_TEST_DATABASE_URL is required")

    job_id = _insert_job(database)
    database.execute(
        """
        UPDATE public.gold_star_adjudication_jobs
        SET available_at = clock_timestamp() + interval '1 day'
        WHERE adjudication_state = 'queued' AND job_id <> %s
        """,
        (job_id,),
    )
    database.execute(
        """
        UPDATE public.gold_star_adjudication_jobs
        SET available_at = clock_timestamp()
        WHERE job_id = %s
        """,
        (job_id,),
    )

    with psycopg.connect(WORKER_DATABASE_URL, autocommit=True) as worker:
        identity = worker.execute(
            "SELECT session_user, current_user, "
            "pg_catalog.current_setting('is_superuser')"
        ).fetchone()
        assert identity == ("gold_star_worker_runtime", "gold_star_worker_runtime", "off")

        with pytest.raises(errors.InsufficientPrivilege):
            worker.execute(
                "SELECT * FROM public.claim_gold_star_adjudication_jobs_v2(1, 60)"
            ).fetchall()
        with pytest.raises(errors.InsufficientPrivilege):
            worker.execute(
                "SELECT job_id FROM public.gold_star_adjudication_jobs LIMIT 1"
            ).fetchall()

        worker.execute("SET ROLE gold_star_worker")
        assert worker.execute("SELECT current_user").fetchone()[0] == "gold_star_worker"
        claimed = worker.execute(
            "SELECT job_id, claim_token "
            "FROM public.claim_gold_star_adjudication_jobs_v2(1, 60)"
        ).fetchone()
        assert claimed is not None
        assert claimed[0] == job_id
        assert isinstance(claimed[1], str) and len(claimed[1]) == 64
        completed = worker.execute(
            """
            SELECT public.complete_gold_star_adjudication_job_v2(
                %s, %s, %s, 'runtime-login-v1',
                'adjudicated_selected', ARRAY['lesson-a']
            )
            """,
            (job_id, claimed[1], uuid.uuid4()),
        ).fetchone()[0]
        assert completed is True

def test_public_cannot_execute_v2_capability_functions(database):
    rows = database.execute(
        """
        SELECT p.proname,
               EXISTS (
                   SELECT 1
                   FROM pg_catalog.aclexplode(
                       COALESCE(
                           p.proacl,
                           pg_catalog.acldefault('f', p.proowner)
                       )
                   ) AS acl
                   WHERE acl.grantee = 0
                     AND acl.privilege_type = 'EXECUTE'
               ) AS public_can_execute
        FROM pg_catalog.pg_proc AS p
        JOIN pg_catalog.pg_namespace AS n ON n.oid = p.pronamespace
        WHERE n.nspname = 'public'
          AND p.proname IN (
              'claim_gold_star_adjudication_jobs_v2',
              'complete_gold_star_adjudication_job_v2'
          )
        ORDER BY p.proname
        """
    ).fetchall()
    assert rows == [
        ("claim_gold_star_adjudication_jobs_v2", False),
        ("complete_gold_star_adjudication_job_v2", False),
    ]


def test_worker_and_ledger_owner_cannot_create_in_public_schema(database):
    privileges = database.execute(
        """
        SELECT
            pg_catalog.has_schema_privilege(
                'gold_star_worker', 'public', 'CREATE'
            ),
            pg_catalog.has_schema_privilege(
                'gold_star_ledger_owner', 'public', 'CREATE'
            )
        """
    ).fetchone()
    assert privileges == (False, False)


def test_two_runtime_workers_claim_distinct_jobs_with_v2_capabilities(database):
    if not WORKER_DATABASE_URL:
        pytest.skip("WORKER_TEST_DATABASE_URL is required")

    from concurrent.futures import ThreadPoolExecutor
    from threading import Barrier

    first_job = _insert_job(database)
    second_job = _insert_job(database)
    database.execute(
        """
        UPDATE public.gold_star_adjudication_jobs
        SET available_at = clock_timestamp() + interval '1 day'
        WHERE adjudication_state = 'queued'
          AND job_id NOT IN (%s, %s)
        """,
        (first_job, second_job),
    )
    database.execute(
        """
        UPDATE public.gold_star_adjudication_jobs
        SET available_at = clock_timestamp()
        WHERE job_id IN (%s, %s)
        """,
        (first_job, second_job),
    )
    barrier = Barrier(2)

    def claim_one():
        with psycopg.connect(WORKER_DATABASE_URL, autocommit=True) as worker:
            worker.execute("SET lock_timeout = '5s'")
            worker.execute("SET statement_timeout = '10s'")
            worker.execute("SET ROLE gold_star_worker")
            barrier.wait(timeout=10)
            return worker.execute(
                "SELECT job_id, claim_token "
                "FROM public.claim_gold_star_adjudication_jobs_v2(1, 60)"
            ).fetchone()

    with ThreadPoolExecutor(max_workers=2) as pool:
        claims = list(pool.map(lambda _: claim_one(), range(2)))

    assert all(claim is not None for claim in claims)
    assert {claim[0] for claim in claims} == {first_job, second_job}
    assert all(isinstance(claim[1], str) and len(claim[1]) == 64 for claim in claims)
    assert claims[0][1] != claims[1][1]


def test_expired_v2_completion_racing_recovery_cannot_reuse_stale_capability(database):
    if not WORKER_DATABASE_URL:
        pytest.skip("WORKER_TEST_DATABASE_URL is required")

    from concurrent.futures import ThreadPoolExecutor
    from threading import Barrier

    job_id = _insert_job(database)
    claim = _claim_v2_as_worker(database, job_id)
    assert claim is not None
    token = claim[1]
    database.execute(
        """
        UPDATE public.gold_star_adjudication_jobs
        SET lease_expires_at = clock_timestamp() - interval '1 second'
        WHERE job_id = %s
        """,
        (job_id,),
    )
    barrier = Barrier(2)

    def attempt_completion():
        with psycopg.connect(WORKER_DATABASE_URL, autocommit=True) as worker:
            worker.execute("SET lock_timeout = '5s'")
            worker.execute("SET statement_timeout = '10s'")
            worker.execute("SET ROLE gold_star_worker")
            barrier.wait(timeout=10)
            with pytest.raises(errors.RaiseException, match="job_lease_not_owned"):
                worker.execute(
                    """
                    SELECT public.complete_gold_star_adjudication_job_v2(
                        %s, %s, %s, 'race-v1', 'adjudicated_selected',
                        ARRAY['lesson-a']
                    )
                    """,
                    (job_id, token, uuid.uuid4()),
                )

    def recover():
        with psycopg.connect(DATABASE_URL, autocommit=True) as admin:
            admin.execute("SET lock_timeout = '5s'")
            admin.execute("SET statement_timeout = '10s'")
            barrier.wait(timeout=10)
            return admin.execute(
                "SELECT public.recover_expired_gold_star_adjudication_leases()"
            ).fetchone()[0]

    with ThreadPoolExecutor(max_workers=2) as pool:
        completion = pool.submit(attempt_completion)
        recovery = pool.submit(recover)
        completion.result(timeout=15)
        recovered_count = recovery.result(timeout=15)

    assert recovered_count == 1
    state, token_hash = database.execute(
        """
        SELECT adjudication_state, claim_token_hash
        FROM public.gold_star_adjudication_jobs
        WHERE job_id = %s
        """,
        (job_id,),
    ).fetchone()
    assert state == "queued"
    assert token_hash is None
    event_count = database.execute(
        """
        SELECT count(*)
        FROM public.gold_star_adjudication_events
        WHERE job_id = %s
          AND reason_code = 'lease_expired_requeued'
        """,
        (job_id,),
    ).fetchone()[0]
    assert event_count == 1


def _enqueue_v2(connection, *, request_id=None, evidence_kind="deterministic_registered",
                plan_id="stakeholder_tradeoffs_v1", plan_version="1",
                span_ids=None, retention="retained"):
    return connection.execute(
        """
        SELECT public.enqueue_gold_star_adjudication_job_v2(
            %s::uuid, %s::char(32), 1::smallint, %s::char(64),
            %s::text[], 'deterministic_recovery'::text,
            'deterministic_or_unresolved_replacement'::text,
            %s::text, %s::text, %s::text, %s::text[], %s::text
        )
        """,
        (
            uuid.uuid4(), request_id or uuid.uuid4().hex, "d" * 64,
            ["lesson-deterministic"], evidence_kind, plan_id, plan_version,
            span_ids or [f"{plan_id}.span_01", f"{plan_id}.span_03"], retention,
        ),
    ).fetchone()[0]


def test_enqueue_v2_persists_deterministic_evidence_and_is_idempotent(database):
    request_id = uuid.uuid4().hex
    first = _enqueue_v2(database, request_id=request_id)
    second = _enqueue_v2(database, request_id=request_id)
    assert first == second
    row = database.execute(
        """
        SELECT evidence_reference_kind, deterministic_plan_id,
               deterministic_plan_version, deterministic_evidence_span_ids,
               deterministic_contribution_retained
        FROM public.gold_star_adjudication_jobs WHERE job_id = %s
        """,
        (first,),
    ).fetchone()
    assert row == (
        "deterministic_registered", "stakeholder_tradeoffs_v1", "1",
        ["stakeholder_tradeoffs_v1.span_01", "stakeholder_tradeoffs_v1.span_03"],
        "retained",
    )


def test_enqueue_v2_idempotency_includes_evidence_package(database):
    request_id = uuid.uuid4().hex
    _enqueue_v2(database, request_id=request_id)
    with pytest.raises(errors.RaiseException, match="idempotency_key_payload_conflict"):
        _enqueue_v2(
            database, request_id=request_id,
            span_ids=["stakeholder_tradeoffs_v1.span_02"],
        )


def test_enqueue_v2_rejects_deterministic_evidence_not_retained(database):
    with pytest.raises(errors.RaiseException, match="deterministic_evidence_not_retained"):
        _enqueue_v2(database, retention="not_verified")


def test_evidence_constraint_rejects_duplicate_or_mismatched_spans(database):
    with pytest.raises(errors.CheckViolation):
        database.execute(
            """
            INSERT INTO public.gold_star_adjudication_jobs (
                job_id, request_id, attempt_ordinal, candidate_set_fingerprint,
                candidate_ids, delivered_answer_provenance, composition_state,
                evidence_reference_kind, deterministic_plan_id,
                deterministic_plan_version, deterministic_evidence_span_ids,
                deterministic_contribution_retained, adjudication_state
            ) VALUES (
                %s, %s, 1, %s, ARRAY['lesson-a'], 'deterministic_recovery',
                'deterministic_or_unresolved_replacement', 'deterministic_registered',
                'stakeholder_tradeoffs_v1', '1',
                ARRAY['stakeholder_tradeoffs_v1.span_01',
                      'stakeholder_tradeoffs_v1.span_01'],
                'retained', 'queued'
            )
            """,
            (uuid.uuid4(), uuid.uuid4().hex, "e" * 64),
        )


def test_worker_claim_returns_persisted_evidence_package(database):
    request_id = uuid.uuid4().hex
    job_id = _enqueue_v2(database, request_id=request_id)
    claimed = _claim_v2_as_worker(database, job_id)
    assert claimed is not None
    row = database.execute(
        """
        SELECT evidence_reference_kind, deterministic_plan_id,
               deterministic_plan_version, deterministic_evidence_span_ids,
               deterministic_contribution_retained
        FROM public.gold_star_adjudication_jobs WHERE job_id = %s
        """,
        (job_id,),
    ).fetchone()
    assert row is not None
    assert row == (
        "deterministic_registered", "stakeholder_tradeoffs_v1", "1",
        ["stakeholder_tradeoffs_v1.span_01", "stakeholder_tradeoffs_v1.span_03"],
        "retained",
    )


def test_web_enqueue_role_has_only_enqueue_function_access(database):
    privileges = database.execute(
        """
        SELECT
            has_function_privilege(
                'gold_star_web_enqueue',
                'public.enqueue_gold_star_adjudication_job_v2(uuid,character,smallint,character,text[],text,text,text,text,text,text[],text)',
                'EXECUTE'
            ),
            has_function_privilege(
                'gold_star_web_enqueue',
                'public.claim_gold_star_adjudication_jobs_v2(integer,integer)',
                'EXECUTE'
            ),
            has_table_privilege('gold_star_web_enqueue',
                'public.gold_star_adjudication_jobs', 'SELECT'),
            has_table_privilege('gold_star_web_enqueue',
                'public.gold_star_adjudication_jobs', 'INSERT')
        """
    ).fetchone()
    assert privileges == (True, False, False, False)


def test_public_and_worker_cannot_enqueue_v2(database):
    denied = database.execute(
        """
        SELECT
            NOT EXISTS (
                SELECT 1
                FROM pg_catalog.pg_proc p,
                     LATERAL pg_catalog.aclexplode(
                         COALESCE(p.proacl, pg_catalog.acldefault('f', p.proowner))
                     ) AS acl
                WHERE p.oid = 'public.enqueue_gold_star_adjudication_job_v2(uuid,character,smallint,character,text[],text,text,text,text,text,text[],text)'::regprocedure
                  AND acl.grantee = 0
                  AND acl.privilege_type = 'EXECUTE'
            ),
            has_function_privilege(
                'gold_star_worker',
                'public.enqueue_gold_star_adjudication_job_v2(uuid,character,smallint,character,text[],text,text,text,text,text,text[],text)',
                'EXECUTE'
            )
        """
    ).fetchone()
    assert denied == (True, False)


def test_enqueue_definer_has_only_column_scoped_ledger_privileges(database):
    privileges = database.execute(
        """
        SELECT
            has_table_privilege('gold_star_enqueue_owner',
                'public.gold_star_adjudication_jobs', 'SELECT'),
            has_table_privilege('gold_star_enqueue_owner',
                'public.gold_star_adjudication_jobs', 'INSERT'),
            has_column_privilege('gold_star_enqueue_owner',
                'public.gold_star_adjudication_jobs', 'candidate_ids', 'SELECT'),
            has_column_privilege('gold_star_enqueue_owner',
                'public.gold_star_adjudication_jobs', 'candidate_ids', 'INSERT'),
            has_column_privilege('gold_star_enqueue_owner',
                'public.gold_star_adjudication_jobs', 'provider_name', 'SELECT'),
            has_table_privilege('gold_star_enqueue_owner',
                'public.gold_star_adjudication_events', 'INSERT')
        """
    ).fetchone()
    assert privileges == (False, False, True, True, False, False)


def test_enqueue_v2_rejects_unavailable_evidence_before_queueing(database):
    with pytest.raises(errors.RaiseException, match="evidence_reference_not_enqueue_eligible"):
        _enqueue_v2(database, evidence_kind="unavailable",
                    plan_id=None, plan_version=None, span_ids=[], retention="not_applicable")
