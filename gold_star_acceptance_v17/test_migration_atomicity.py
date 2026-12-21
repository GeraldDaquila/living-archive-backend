"""Disposable-DB probes for migration 0003 preflight and transaction atomicity.

Run only after canonical migrations 0001 and 0002 have been applied to a fresh,
disposable PostgreSQL 18 database, and before candidate migration 0003 is applied.
The database must have the constrained roles and migration-executor membership
created by bootstrap_and_migrate.bootstrap().
"""
from __future__ import annotations

import os
from pathlib import Path

import psycopg

ROOT = Path(__file__).resolve().parent
MIGRATION = (ROOT / "migrations" / "0003_gold_star_authenticated_worker_claim_fencing.sql").read_text()


def db_url() -> str:
    value = os.environ.get("MIGRATION_DATABASE_URL")
    if not value:
        raise RuntimeError("MIGRATION_DATABASE_URL is required")
    return value


def schema_snapshot(conn: psycopg.Connection) -> tuple:
    columns = conn.execute(
        """SELECT column_name, data_type, is_nullable, column_default
             FROM information_schema.columns
            WHERE table_schema='public' AND table_name='gold_star_adjudication_jobs'
            ORDER BY ordinal_position"""
    ).fetchall()
    worker_table = conn.execute(
        "SELECT to_regclass('public.gold_star_worker_principals')"
    ).fetchone()[0]
    constraint = conn.execute(
        """SELECT conname, pg_get_constraintdef(oid)
             FROM pg_constraint
            WHERE conrelid='public.gold_star_adjudication_jobs'::regclass
            ORDER BY conname"""
    ).fetchall()
    routines = conn.execute(
        """SELECT p.proname, pg_get_function_identity_arguments(p.oid),
                  p.proowner, p.proacl, p.prosrc, p.prosecdef,
                  p.proconfig, pg_get_function_result(p.oid)
             FROM pg_proc p JOIN pg_namespace n ON n.oid=p.pronamespace
            WHERE n.nspname='public'
            ORDER BY p.proname, pg_get_function_identity_arguments(p.oid)"""
    ).fetchall()
    schema_state = conn.execute(
        "SELECT nspowner, nspacl FROM pg_namespace WHERE nspname='public'"
    ).fetchone()
    table_acls = conn.execute(
        """SELECT c.relname, c.relowner, c.relacl
             FROM pg_class c JOIN pg_namespace n ON n.oid=c.relnamespace
            WHERE n.nspname='public' AND c.relname IN (
              'gold_star_adjudication_jobs', 'gold_star_adjudication_events',
              'gold_star_adjudication_results', 'provider_capacity_reservations'
            ) ORDER BY c.relname"""
    ).fetchall()
    memberships = conn.execute(
        """SELECT member_role.rolname, granted_role.rolname,
                  membership.admin_option, membership.inherit_option, membership.set_option
             FROM pg_auth_members membership
             JOIN pg_roles member_role ON member_role.oid=membership.member
             JOIN pg_roles granted_role ON granted_role.oid=membership.roleid
            WHERE member_role.rolname IN (
              'ledger_migration_executor', 'ledger_admin_login', 'ledger_recovery_login'
            ) ORDER BY 1, 2"""
    ).fetchall()
    return (tuple(columns), worker_table, tuple(constraint), tuple(routines),
            schema_state, tuple(table_acls), tuple(memberships))


def assert_no_claim_fencing_objects(conn: psycopg.Connection) -> None:
    names = {row[0] for row in conn.execute(
        "SELECT column_name FROM information_schema.columns "
        "WHERE table_schema='public' AND table_name='gold_star_adjudication_jobs'"
    ).fetchall()}
    assert not ({"claim_generation", "claim_token", "claim_token_issued_at"} & names), names
    assert conn.execute(
        "SELECT to_regclass('public.gold_star_worker_principals')"
    ).fetchone()[0] is None


def probe_injected_failure(conn: psycopg.Connection) -> None:
    before = schema_snapshot(conn)
    injected = MIGRATION.rsplit("COMMIT;", 1)
    assert len(injected) == 2, "candidate must contain exactly one terminal COMMIT"
    failing_sql = injected[0] + "SELECT 1 / 0;\nCOMMIT;"
    try:
        conn.execute(failing_sql, prepare=False)
    except psycopg.Error:
        # Explicitly clear the aborted transaction before inspecting catalog state.
        conn.execute("ROLLBACK")
    else:
        conn.execute("ROLLBACK")
        raise AssertionError("injected failure did not abort migration")
    after = schema_snapshot(conn)
    assert after == before, "catalog snapshot changed despite transactional rollback"
    assert_no_claim_fencing_objects(conn)


def probe_legacy_claim_preflight(conn: psycopg.Connection) -> None:
    before = schema_snapshot(conn)
    conn.execute(
        """INSERT INTO public.gold_star_adjudication_jobs (
             job_id, request_id, attempt_ordinal, candidate_set_fingerprint,
             candidate_ids, delivered_answer_provenance, composition_state,
             adjudication_state, claimed_at, lease_expires_at, worker_id
           ) VALUES (
             'f0000000-0000-4000-8000-000000000001',
             'f0000000000000000000000000000001', 1, repeat('a', 64),
             ARRAY['candidate-a'], 'unknown', 'unknown', 'claimed',
             clock_timestamp(), clock_timestamp() + interval '1 minute',
             'f0000000-0000-4000-8000-000000000002'
           )"""
    )
    try:
        conn.execute(MIGRATION, prepare=False)
    except psycopg.Error as exc:
        conn.execute("ROLLBACK")
        assert "legacy_claims_must_be_drained_before_migration_0003" in str(exc), str(exc)
    else:
        conn.execute("ROLLBACK")
        raise AssertionError("migration did not reject an active legacy claim")
    after = schema_snapshot(conn)
    assert after == before, "preflight rejection changed the schema or routine catalog"
    assert_no_claim_fencing_objects(conn)
    conn.execute(
        "DELETE FROM public.gold_star_adjudication_jobs "
        "WHERE job_id='f0000000-0000-4000-8000-000000000001'"
    )


def main() -> None:
    with psycopg.connect(db_url(), autocommit=True) as conn:
        probe_injected_failure(conn)
        probe_legacy_claim_preflight(conn)
    print("MIGRATION_ATOMICITY_PROBES_PASS=2/2")


if __name__ == "__main__":
    main()

