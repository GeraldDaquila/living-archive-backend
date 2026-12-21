"""Independent-login acceptance tests for authenticated Gold Star worker claims."""
from __future__ import annotations

import os
import uuid
from concurrent.futures import ThreadPoolExecutor
from threading import Barrier, Event
import time

import psycopg
import pytest
from psycopg.rows import dict_row


def url(name: str) -> str:
    value = os.environ.get(name)
    if not value:
        pytest.skip(f"{name} is required for isolated acceptance tests")
    return value


@pytest.fixture(autouse=True)
def isolate_preexisting_queued_jobs():
    # Each test owns the jobs it inserts. Park queued rows left by earlier
    # tests so claim selection cannot consume another test's fixture.
    with psycopg.connect(url("MIGRATION_DATABASE_URL"), autocommit=True) as conn:
        conn.execute(
            "UPDATE public.gold_star_adjudication_jobs "
            "SET available_at = 'infinity' "
            "WHERE adjudication_state = 'queued'"
        )


def insert_job(conn, request_id: str | None = None) -> uuid.UUID:
    job_id = uuid.uuid4()
    conn.execute(
        """INSERT INTO public.gold_star_adjudication_jobs (
             job_id, request_id, attempt_ordinal, candidate_set_fingerprint,
             candidate_ids, delivered_answer_provenance, composition_state,
             adjudication_state
           ) VALUES (%s,%s,1,%s,%s,'provider_composition',
                     'provider_candidate_delivered','queued')""",
        (job_id, request_id or uuid.uuid4().hex, "a" * 64, ["candidate-a", "candidate-b"]),
    )
    return job_id


def stable_worker_id(database_role: str) -> uuid.UUID:
    # Keep mappings stable across tests; changing an identity with active claims
    # is intentionally rejected by the migration.
    return uuid.uuid5(uuid.NAMESPACE_DNS, f"gold-star-worker:{database_role}")


def register_worker(database_role: str) -> uuid.UUID:
    worker_id = stable_worker_id(database_role)
    with psycopg.connect(url("ADMIN_DATABASE_URL"), autocommit=True) as conn:
        conn.execute("SET ROLE gold_star_ledger_admin")
        conn.execute(
            "SELECT public.gold_star_register_worker_principal(%s::name,%s::uuid)",
            (database_role, worker_id),
        )
    return worker_id


def claim(worker_url: str):
    with psycopg.connect(worker_url, autocommit=True, row_factory=dict_row) as conn:
        row = conn.execute(
            "SELECT * FROM public.claim_gold_star_adjudication_jobs(1,60)"
        ).fetchone()
        return row


def test_worker_identity_is_database_login_and_worker_has_no_table_access():
    worker_id = register_worker("ledger_worker_a")
    with psycopg.connect(url("WORKER_A_DATABASE_URL"), autocommit=True) as conn:
        assert conn.execute("SELECT session_user").fetchone()[0] == "ledger_worker_a"
        assert conn.execute("SELECT current_user").fetchone()[0] == "ledger_worker_a"
        with pytest.raises(psycopg.errors.InsufficientPrivilege):
            conn.execute("SELECT count(*) FROM public.gold_star_adjudication_jobs")
        assert conn.execute(
            "SELECT has_function_privilege(current_user, "
            "'public.claim_gold_star_adjudication_jobs(integer,integer)','EXECUTE')"
        ).fetchone()[0]


def test_two_workers_claim_distinct_jobs_concurrently():
    register_worker("ledger_worker_a")
    register_worker("ledger_worker_b")
    with psycopg.connect(url("MIGRATION_DATABASE_URL"), autocommit=True) as conn:
        insert_job(conn)
        insert_job(conn)
    barrier = Barrier(2)

    def run(worker_url):
        barrier.wait(timeout=10)
        return claim(worker_url)

    with ThreadPoolExecutor(max_workers=2) as pool:
        rows = list(pool.map(run, [url("WORKER_A_DATABASE_URL"), url("WORKER_B_DATABASE_URL")]))
    assert all(rows)
    assert rows[0]["job_id"] != rows[1]["job_id"]
    for row in rows:
        assert row["claim_generation"] >= 1
        assert row["claim_token"] is not None
        assert row["claim_token_issued_at"] is not None


def test_wrong_worker_cannot_complete_another_workers_claim():
    register_worker("ledger_worker_a")
    register_worker("ledger_worker_b")
    with psycopg.connect(url("MIGRATION_DATABASE_URL"), autocommit=True) as conn:
        insert_job(conn)
    claimed = claim(url("WORKER_A_DATABASE_URL"))
    assert claimed
    job_id = claimed["job_id"]
    generation, token = claimed["claim_generation"], claimed["claim_token"]
    with psycopg.connect(url("WORKER_B_DATABASE_URL"), autocommit=True) as conn:
        with pytest.raises(psycopg.errors.RaiseException, match="job_claim_fence_rejected"):
            conn.execute(
                """SELECT public.complete_gold_star_adjudication_job(
                     %s,%s,%s,%s,'v1','adjudicated_selected',
                     ARRAY['candidate-a'],'{}','{}','{}','{}','{}','{}',FALSE,
                     'test-provider','test-model')""",
                (job_id, generation, token, uuid.uuid4()),
            )


def test_disabled_worker_loses_claim_execution():
    register_worker("ledger_worker_a")
    with psycopg.connect(url("ADMIN_DATABASE_URL"), autocommit=True) as conn:
        conn.execute("SET ROLE gold_star_ledger_admin")
        conn.execute("SELECT public.gold_star_disable_worker_principal('ledger_worker_a'::name)")
    with psycopg.connect(url("WORKER_A_DATABASE_URL"), autocommit=True) as conn:
        with pytest.raises(psycopg.errors.InsufficientPrivilege):
            conn.execute("SELECT * FROM public.claim_gold_star_adjudication_jobs(1,60)")


def test_expired_claim_is_recovered_and_stale_worker_is_fenced_after_reassignment():
    register_worker("ledger_worker_a")
    register_worker("ledger_worker_b")
    with psycopg.connect(url("MIGRATION_DATABASE_URL"), autocommit=True) as conn:
        job_id = insert_job(conn)

    first_claim = claim(url("WORKER_A_DATABASE_URL"))
    assert first_claim and first_claim["job_id"] == job_id
    old_generation, old_token = first_claim["claim_generation"], first_claim["claim_token"]

    # The migration executor is used only as a controlled test fixture to age
    # the lease; it is not the worker identity under test.
    with psycopg.connect(url("MIGRATION_DATABASE_URL"), autocommit=True) as conn:
        conn.execute(
            "UPDATE public.gold_star_adjudication_jobs "
            "SET lease_expires_at = clock_timestamp() - interval '1 second' "
            "WHERE job_id = %s",
            (job_id,),
        )

    with psycopg.connect(url("RECOVERY_DATABASE_URL"), autocommit=True) as conn:
        conn.execute("SET ROLE gold_star_ledger_recovery")
        recovered = conn.execute(
            "SELECT public.recover_expired_gold_star_adjudication_leases()"
        ).fetchone()[0]
        assert recovered == 1

    with psycopg.connect(url("MIGRATION_DATABASE_URL"), autocommit=True) as conn:
        conn.execute(
            "UPDATE public.gold_star_adjudication_jobs "
            "SET available_at = clock_timestamp() - interval '1 second' "
            "WHERE job_id = %s AND adjudication_state = 'queued'",
            (job_id,),
        )

    second_claim = claim(url("WORKER_B_DATABASE_URL"))
    assert second_claim and second_claim["job_id"] == job_id
    new_generation, new_token = second_claim["claim_generation"], second_claim["claim_token"]
    assert new_generation == old_generation + 1
    assert new_token != old_token

    with psycopg.connect(url("WORKER_A_DATABASE_URL"), autocommit=True) as conn:
        with pytest.raises(psycopg.errors.RaiseException, match="job_claim_fence_rejected"):
            conn.execute(
                """SELECT public.complete_gold_star_adjudication_job(
                     %s,%s,%s,%s,'stale-v1','adjudicated_selected',
                     ARRAY['candidate-a'],'{}','{}','{}','{}','{}','{}',FALSE,
                     'test-provider','test-model')""",
                (job_id, old_generation, old_token, uuid.uuid4()),
            )

    # A rejected stale completion must not append a result or change the live claim.
    with psycopg.connect(url("MIGRATION_DATABASE_URL"), autocommit=True) as conn:
        state = conn.execute(
            "SELECT adjudication_state, worker_id, claim_generation, claim_token "
            "FROM public.gold_star_adjudication_jobs WHERE job_id = %s", (job_id,)
        ).fetchone()
        result_count = conn.execute(
            "SELECT count(*) FROM public.gold_star_adjudication_results WHERE job_id = %s",
            (job_id,),
        ).fetchone()[0]
        assert state[0] == "claimed"
        assert state[2] == new_generation
        assert state[3] == new_token
        assert result_count == 0

    with psycopg.connect(url("WORKER_B_DATABASE_URL"), autocommit=True) as conn:
        completed = conn.execute(
            """SELECT public.complete_gold_star_adjudication_job(
                 %s,%s,%s,%s,'current-v1','adjudicated_selected',
                 ARRAY['candidate-a'],'{}','{}','{}','{}','{}','{}',FALSE,
                 'test-provider','test-model')""",
            (job_id, new_generation, new_token, uuid.uuid4()),
        ).fetchone()[0]
        assert completed is True


def test_worker_cannot_execute_admin_or_recovery_functions():
    register_worker("ledger_worker_a")
    with psycopg.connect(url("WORKER_A_DATABASE_URL"), autocommit=True) as conn:
        for signature in (
            "public.gold_star_register_worker_principal(name,uuid)",
            "public.gold_star_disable_worker_principal(name)",
            "public.recover_expired_gold_star_adjudication_leases()",
        ):
            allowed = conn.execute(
                "SELECT has_function_privilege(current_user, %s, 'EXECUTE')", (signature,)
            ).fetchone()[0]
            assert allowed is False


def test_admin_and_recovery_roles_are_separated():
    with psycopg.connect(url("ADMIN_DATABASE_URL"), autocommit=True) as conn:
        conn.execute("SET ROLE gold_star_ledger_admin")
        assert conn.execute(
            "SELECT has_function_privilege(current_user, "
            "'public.gold_star_register_worker_principal(name,uuid)', 'EXECUTE')"
        ).fetchone()[0] is True
        assert conn.execute(
            "SELECT has_function_privilege(current_user, "
            "'public.recover_expired_gold_star_adjudication_leases()', 'EXECUTE')"
        ).fetchone()[0] is False
    with psycopg.connect(url("RECOVERY_DATABASE_URL"), autocommit=True) as conn:
        conn.execute("SET ROLE gold_star_ledger_recovery")
        assert conn.execute(
            "SELECT has_function_privilege(current_user, "
            "'public.recover_expired_gold_star_adjudication_leases()', 'EXECUTE')"
        ).fetchone()[0] is True
        assert conn.execute(
            "SELECT has_function_privilege(current_user, "
            "'public.gold_star_register_worker_principal(name,uuid)', 'EXECUTE')"
        ).fetchone()[0] is False


def test_disabling_worker_revokes_active_claim_and_reregistration_cannot_revive_token():
    worker_id = register_worker("ledger_worker_a")
    with psycopg.connect(url("MIGRATION_DATABASE_URL"), autocommit=True) as conn:
        job_id = insert_job(conn)
    claimed = claim(url("WORKER_A_DATABASE_URL"))
    assert claimed and claimed["job_id"] == job_id
    old_generation, old_token = claimed["claim_generation"], claimed["claim_token"]

    with psycopg.connect(url("ADMIN_DATABASE_URL"), autocommit=True) as conn:
        conn.execute("SET ROLE gold_star_ledger_admin")
        assert conn.execute(
            "SELECT public.gold_star_disable_worker_principal('ledger_worker_a'::name)"
        ).fetchone()[0] is True

    with psycopg.connect(url("MIGRATION_DATABASE_URL"), autocommit=True) as conn:
        row = conn.execute(
            "SELECT adjudication_state, claim_token, claim_generation "
            "FROM public.gold_star_adjudication_jobs WHERE job_id = %s", (job_id,)
        ).fetchone()
        assert row[0] == "queued"
        assert row[1] is None
        assert row[2] == old_generation

    # Re-registering the same login and UUID must not restore the invalidated claim.
    with psycopg.connect(url("ADMIN_DATABASE_URL"), autocommit=True) as conn:
        conn.execute("SET ROLE gold_star_ledger_admin")
        conn.execute(
            "SELECT public.gold_star_register_worker_principal(%s::name,%s::uuid)",
            ("ledger_worker_a", worker_id),
        )
    with psycopg.connect(url("WORKER_A_DATABASE_URL"), autocommit=True) as conn:
        with pytest.raises(psycopg.errors.RaiseException, match="job_claim_fence_rejected"):
            conn.execute(
                "SELECT public.complete_gold_star_adjudication_job("
                "%s,%s,%s,%s,'revoked-v1','adjudicated_selected',"
                "ARRAY['candidate-a'],'{}','{}','{}','{}','{}','{}',FALSE,"
                "'test-provider','test-model')",
                (job_id, old_generation, old_token, uuid.uuid4()),
            )


def test_worker_column_level_table_grant_is_rejected_on_next_authentication():
    register_worker("ledger_worker_a")
    with psycopg.connect(url("BOOTSTRAP_DATABASE_URL"), autocommit=True) as conn:
        conn.execute(
            "GRANT SELECT (request_id) ON public.gold_star_adjudication_jobs TO ledger_worker_a"
        )
    try:
        with psycopg.connect(url("WORKER_A_DATABASE_URL"), autocommit=True) as conn:
            with pytest.raises(
                psycopg.errors.RaiseException,
                match="worker_database_identity_not_authorized",
            ):
                conn.execute("SELECT * FROM public.claim_gold_star_adjudication_jobs(1,60)")
    finally:
        with psycopg.connect(url("BOOTSTRAP_DATABASE_URL"), autocommit=True) as conn:
            conn.execute(
                "REVOKE SELECT (request_id) ON public.gold_star_adjudication_jobs FROM ledger_worker_a"
            )


def test_legacy_named_role_acl_residue_is_removed():
    # bootstrap_and_migrate.py seeded explicit grants to these login roles on
    # the legacy overloads before migration 0003. The new migration must not
    # preserve those grants through CREATE OR REPLACE or replacement routines.
    with psycopg.connect(url("WORKER_A_DATABASE_URL"), autocommit=True) as conn:
        assert conn.execute(
            "SELECT has_function_privilege(current_user, "
            "'public.recover_expired_gold_star_adjudication_leases()', 'EXECUTE')"
        ).fetchone()[0] is False
    with psycopg.connect(url("WORKER_B_DATABASE_URL"), autocommit=True) as conn:
        assert conn.execute(
            "SELECT has_function_privilege(current_user, "
            "'public.recover_expired_gold_star_adjudication_leases()', 'EXECUTE')"
        ).fetchone()[0] is False
    with psycopg.connect(url("ADMIN_DATABASE_URL"), autocommit=True) as conn:
        assert conn.execute(
            "SELECT has_function_privilege(current_user, "
            "'public.recover_expired_gold_star_adjudication_leases()', 'EXECUTE')"
        ).fetchone()[0] is False
    with psycopg.connect(url("MIGRATION_DATABASE_URL"), autocommit=True) as conn:
        assert conn.execute(
            "SELECT has_function_privilege(current_user, "
            "'public.recover_expired_gold_star_adjudication_leases()', 'EXECUTE')"
        ).fetchone()[0] is False


def test_post_registration_role_membership_invalidates_worker_authentication():
    register_worker("ledger_worker_a")
    # NOINHERIT does not make membership harmless: the authentication contract
    # rejects all additional memberships, not merely inherited privileges.
    with psycopg.connect(url("BOOTSTRAP_DATABASE_URL"), autocommit=True) as conn:
        conn.execute("GRANT gold_star_worker_extra TO ledger_worker_a")
    try:
        with psycopg.connect(url("WORKER_A_DATABASE_URL"), autocommit=True) as conn:
            with pytest.raises(
                psycopg.errors.RaiseException,
                match="worker_database_identity_not_authorized",
            ):
                conn.execute("SELECT * FROM public.claim_gold_star_adjudication_jobs(1,60)")
    finally:
        with psycopg.connect(url("BOOTSTRAP_DATABASE_URL"), autocommit=True) as conn:
            conn.execute("REVOKE gold_star_worker_extra FROM ledger_worker_a")


def test_disable_waits_for_inflight_completion_and_then_preserves_terminal_result():
    register_worker("ledger_worker_a")
    with psycopg.connect(url("MIGRATION_DATABASE_URL"), autocommit=True) as conn:
        job_id = insert_job(conn)
    claimed = claim(url("WORKER_A_DATABASE_URL"))
    assert claimed and claimed["job_id"] == job_id

    worker_conn = psycopg.connect(url("WORKER_A_DATABASE_URL"), autocommit=False)
    try:
        worker_pid = worker_conn.execute("SELECT pg_backend_pid()").fetchone()[0]
        completed = worker_conn.execute(
            """SELECT public.complete_gold_star_adjudication_job(
                 %s,%s,%s,%s,'race-v1','adjudicated_selected',
                 ARRAY['candidate-a'],'{}','{}','{}','{}','{}','{}',FALSE,
                 'test-provider','test-model')""",
            (job_id, claimed["claim_generation"], claimed["claim_token"], uuid.uuid4()),
        ).fetchone()[0]
        assert completed is True

        disable_started = Event()
        disable_application_name = "gold_star_disable_race_v17"

        def disable_worker():
            with psycopg.connect(url("ADMIN_DATABASE_URL"), autocommit=True) as admin_conn:
                admin_conn.execute("SET ROLE gold_star_ledger_admin")
                admin_conn.execute(
                    "SELECT pg_catalog.set_config('application_name', %s, false)",
                    (disable_application_name,),
                )
                disable_started.set()
                return admin_conn.execute(
                    "SELECT public.gold_star_disable_worker_principal('ledger_worker_a'::name)"
                ).fetchone()[0]

        with ThreadPoolExecutor(max_workers=1) as pool:
            future = pool.submit(disable_worker)
            try:
                assert disable_started.wait(timeout=5)

                deadline = time.monotonic() + 10
                observed_expected_blocker = False
                last_wait_state = None
                with psycopg.connect(url("MIGRATION_DATABASE_URL"), autocommit=True) as observer:
                    while time.monotonic() < deadline:
                        wait_state = observer.execute(
                            """SELECT activity.state,
                                      activity.wait_event_type,
                                      activity.pid,
                                      pg_catalog.pg_blocking_pids(activity.pid)
                                 FROM pg_catalog.pg_stat_activity AS activity
                                WHERE activity.application_name = %s
                                  AND activity.usename = 'ledger_admin_login'
                                ORDER BY activity.query_start DESC
                                LIMIT 1""",
                            (disable_application_name,),
                        ).fetchone()
                        last_wait_state = wait_state
                        if wait_state and worker_pid in wait_state[3]:
                            observed_expected_blocker = True
                            break
                        time.sleep(0.05)
            finally:
                # Always release the worker's transaction before the executor
                # context waits for the disable task, even when the blocker
                # assertion or observer query fails.
                worker_conn.commit()

            assert observed_expected_blocker, (
                "disablement was not observed blocked by the worker completion transaction; "
                f"worker_pid={worker_pid}, last_wait_state={last_wait_state!r}"
            )
            assert future.result(timeout=10) is True
    finally:
        worker_conn.close()

    with psycopg.connect(url("MIGRATION_DATABASE_URL"), autocommit=True) as conn:
        row = conn.execute(
            "SELECT adjudication_state FROM public.gold_star_adjudication_jobs WHERE job_id=%s",
            (job_id,),
        ).fetchone()
        result_count = conn.execute(
            "SELECT count(*) FROM public.gold_star_adjudication_results WHERE job_id=%s",
            (job_id,),
        ).fetchone()[0]
        assert row[0] == "adjudicated_selected"
        assert result_count == 1

