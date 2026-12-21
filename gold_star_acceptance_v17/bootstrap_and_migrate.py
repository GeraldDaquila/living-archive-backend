"""Disposable PostgreSQL 18 bootstrap and migration runner for ledger migration 0003.

Required environment variables:
  BOOTSTRAP_DATABASE_URL   superuser URL for disposable database only
  MIGRATION_DATABASE_URL   login URL for ledger_migration_executor
  WORKER_A_DATABASE_URL    independent worker login
  WORKER_B_DATABASE_URL    independent worker login
  ADMIN_DATABASE_URL       login granted membership in gold_star_ledger_admin
  RECOVERY_DATABASE_URL    login granted membership in gold_star_ledger_recovery
  MIGRATION_PASSWORD, WORKER_A_PASSWORD, WORKER_B_PASSWORD,
  ADMIN_PASSWORD, RECOVERY_PASSWORD

Never point this harness at production.
"""
from __future__ import annotations

import os
from pathlib import Path

import psycopg

ROOT = Path(__file__).resolve().parent
REPOSITORY_MIGRATIONS = Path(os.environ.get("REPOSITORY_MIGRATIONS_DIR", "migrations"))
CANDIDATE_MIGRATION = ROOT / "migrations" / "0003_gold_star_authenticated_worker_claim_fencing.sql"


def required(name: str) -> str:
    value = os.environ.get(name)
    if not value:
        raise RuntimeError(f"missing required environment variable: {name}")
    return value


def quote_literal(value: str) -> str:
    return "'" + value.replace("'", "''") + "'"


def bootstrap() -> None:
    # This block is for a newly-created, disposable database only.
    with psycopg.connect(required("BOOTSTRAP_DATABASE_URL"), autocommit=True) as conn:
        roles = [
            "gold_star_ledger_owner",
            "gold_star_ledger_schema_owner",
            "gold_star_ledger_admin",
            "gold_star_ledger_recovery",
            "gold_star_worker_extra",
        ]
        for role in roles:
            conn.execute(
                f"CREATE ROLE {role} NOLOGIN NOSUPERUSER NOCREATEDB NOCREATEROLE "
                "NOREPLICATION NOBYPASSRLS NOINHERIT"
            )

        logins = {
            "ledger_migration_executor": "MIGRATION_PASSWORD",
            "ledger_worker_a": "WORKER_A_PASSWORD",
            "ledger_worker_b": "WORKER_B_PASSWORD",
            "ledger_admin_login": "ADMIN_PASSWORD",
            "ledger_recovery_login": "RECOVERY_PASSWORD",
        }
        for role, password_env in logins.items():
            password = required(password_env)
            conn.execute(
                f"CREATE ROLE {role} LOGIN PASSWORD {quote_literal(password)} "
                "NOSUPERUSER NOCREATEDB NOCREATEROLE NOREPLICATION NOBYPASSRLS NOINHERIT"
            )

        conn.execute(
            "GRANT gold_star_ledger_owner TO ledger_migration_executor "
            "WITH ADMIN FALSE, INHERIT FALSE, SET TRUE"
        )
        conn.execute(
            "GRANT gold_star_ledger_schema_owner TO ledger_migration_executor "
            "WITH ADMIN FALSE, INHERIT FALSE, SET TRUE"
        )
        conn.execute(
            "GRANT gold_star_ledger_admin TO ledger_admin_login "
            "WITH ADMIN FALSE, INHERIT FALSE, SET TRUE"
        )
        conn.execute(
            "GRANT gold_star_ledger_recovery TO ledger_recovery_login "
            "WITH ADMIN FALSE, INHERIT FALSE, SET TRUE"
        )
        conn.execute("ALTER SCHEMA public OWNER TO ledger_migration_executor")
        database_name = conn.execute("SELECT current_database()").fetchone()[0]
        quoted_database = '"' + database_name.replace('"', '""') + '"'
        # PostgreSQL requires CREATE on the database to transfer schema
        # ownership. This is temporary and is revoked after candidate 0003.
        conn.execute(
            f"GRANT CREATE ON DATABASE {quoted_database} TO gold_star_ledger_schema_owner, ledger_migration_executor"
        )


def apply_baseline_migrations() -> None:
    # Run canonical migrations 0001/0002 as the schema owner before candidate
    # 0003. This lets the atomicity probes snapshot the exact pre-migration DB.
    with psycopg.connect(required("MIGRATION_DATABASE_URL"), autocommit=True) as conn:
        for filename in (
            "0001_gold_star_adjudication_ledger.sql",
            "0002_gold_star_queue_operations.sql",
        ):
            path = REPOSITORY_MIGRATIONS / filename
            if not path.is_file():
                raise RuntimeError(f"missing repository migration: {path}")
            conn.execute(path.read_text(encoding="utf-8"), prepare=False)
            if filename == "0002_gold_star_queue_operations.sql":
                # Seed named-role legacy ACL residue for migration 0003 to remove.
                conn.execute(
                    "GRANT EXECUTE ON FUNCTION public.claim_gold_star_adjudication_jobs(UUID, INTEGER, INTEGER) "
                    "TO ledger_worker_a, ledger_admin_login"
                )
                conn.execute(
                    "GRANT EXECUTE ON FUNCTION public.complete_gold_star_adjudication_job(UUID, UUID, UUID, TEXT, TEXT, TEXT[], TEXT[], TEXT[], JSONB, TEXT[], TEXT[], TEXT[], BOOLEAN, TEXT, TEXT) "
                    "TO ledger_worker_b, ledger_admin_login"
                )
                conn.execute(
                    "GRANT EXECUTE ON FUNCTION public.recover_expired_gold_star_adjudication_leases() "
                    "TO ledger_worker_a, ledger_worker_b, ledger_admin_login"
                )


def apply_candidate_migration() -> None:
    with psycopg.connect(required("MIGRATION_DATABASE_URL"), autocommit=True) as conn:
        if not CANDIDATE_MIGRATION.is_file():
            raise RuntimeError(f"missing candidate migration: {CANDIDATE_MIGRATION}")
        conn.execute(CANDIDATE_MIGRATION.read_text(encoding="utf-8"), prepare=False)


def finalize_role_membership() -> None:
    # The executor needs temporary SET membership to transfer function ownership.
    # Remove it after migration so the deployment credential cannot assume the
    # SECURITY DEFINER owner role after installation.
    with psycopg.connect(required("BOOTSTRAP_DATABASE_URL"), autocommit=True) as conn:
        conn.execute(
            "REVOKE gold_star_ledger_owner FROM ledger_migration_executor"
        )
        conn.execute(
            "REVOKE gold_star_ledger_schema_owner FROM ledger_migration_executor"
        )
        database_name = conn.execute("SELECT current_database()").fetchone()[0]
        quoted_database = '"' + database_name.replace('"', '""') + '"'
        conn.execute(
            f"REVOKE CREATE ON DATABASE {quoted_database} FROM gold_star_ledger_schema_owner, ledger_migration_executor"
        )
        # Disposable test fixture access only: the executor is not an owner.
        conn.execute("GRANT USAGE ON SCHEMA public TO ledger_migration_executor")
        conn.execute(
            "GRANT SELECT ON public.gold_star_adjudication_jobs, "
            "public.gold_star_adjudication_events, public.gold_star_adjudication_results, "
            "public.provider_capacity_reservations, public.gold_star_worker_principals "
            "TO ledger_migration_executor"
        )
        conn.execute(
            "GRANT INSERT ON public.gold_star_adjudication_jobs TO ledger_migration_executor"
        )
        conn.execute(
            "GRANT UPDATE (lease_expires_at, available_at) "
            "ON public.gold_star_adjudication_jobs TO ledger_migration_executor"
        )


def verify_migration() -> None:
    with psycopg.connect(required("MIGRATION_DATABASE_URL"), autocommit=True) as conn:
        row = conn.execute(
            """SELECT
                 (SELECT count(*) FROM information_schema.columns
                   WHERE table_schema='public' AND table_name='gold_star_adjudication_jobs'
                     AND column_name IN ('claim_generation','claim_token','claim_token_issued_at')),
                 (SELECT count(*) FROM pg_proc p JOIN pg_namespace n ON n.oid=p.pronamespace
                   WHERE n.nspname='public' AND p.proname='claim_gold_star_adjudication_jobs'
                     AND pg_get_function_identity_arguments(p.oid)='p_limit integer, p_lease_seconds integer'),
                 (SELECT count(*) FROM pg_proc p JOIN pg_namespace n ON n.oid=p.pronamespace
                   WHERE n.nspname='public' AND p.proname='complete_gold_star_adjudication_job'
                     AND pg_get_function_identity_arguments(p.oid) LIKE 'p_job_id uuid, p_claim_generation bigint%')
            """
        ).fetchone()
        if row != (3, 1, 1):
            raise AssertionError(f"migration shape mismatch: {row!r}")
        memberships = conn.execute(
            "SELECT pg_catalog.pg_has_role('ledger_migration_executor', "
            "'gold_star_ledger_owner', 'MEMBER'), "
            "pg_catalog.pg_has_role('ledger_migration_executor', "
            "'gold_star_ledger_schema_owner', 'MEMBER')"
        ).fetchone()
        if memberships != (False, False):
            raise AssertionError(f"migration executor retained owner-role membership: {memberships!r}")
        ownership = conn.execute(
            """SELECT
                 (SELECT nspowner = (SELECT oid FROM pg_roles WHERE rolname='gold_star_ledger_schema_owner')
                    FROM pg_namespace WHERE nspname='public'),
                 (SELECT count(*) FROM pg_class c JOIN pg_namespace n ON n.oid=c.relnamespace
                   WHERE n.nspname='public'
                     AND c.relname IN ('gold_star_adjudication_jobs','gold_star_adjudication_events',
                       'gold_star_adjudication_results','provider_capacity_reservations',
                       'gold_star_worker_principals')
                     AND c.relowner = (SELECT oid FROM pg_roles WHERE rolname='gold_star_ledger_schema_owner')),
                 (SELECT count(*) FROM pg_namespace n JOIN pg_class c ON c.relnamespace=n.oid
                   WHERE n.nspname='public' AND c.relowner=(SELECT oid FROM pg_roles
                     WHERE rolname='ledger_migration_executor')),
                 pg_catalog.has_database_privilege('gold_star_ledger_schema_owner',
                     pg_catalog.current_database(), 'CREATE'),
                 pg_catalog.has_database_privilege('ledger_migration_executor',
                     pg_catalog.current_database(), 'CREATE')
            """
        ).fetchone()
        if ownership != (True, 5, 0, False, False):
            raise AssertionError(f"schema/table ownership transfer failed: {ownership!r}")
        function_owners = conn.execute(
            """SELECT count(*)
                 FROM pg_proc p JOIN pg_namespace n ON n.oid=p.pronamespace
                WHERE n.nspname='public'
                  AND p.proname IN (
                    'gold_star_authenticated_worker_id',
                    'gold_star_register_worker_principal',
                    'gold_star_disable_worker_principal',
                    'recover_expired_gold_star_adjudication_leases',
                    'claim_gold_star_adjudication_jobs',
                    'complete_gold_star_adjudication_job'
                  )
                  AND p.proowner=(SELECT oid FROM pg_roles WHERE rolname='gold_star_ledger_owner')"""
        ).fetchone()[0]
        if function_owners != 6:
            raise AssertionError(f"SECURITY DEFINER function ownership mismatch: {function_owners!r}")


if __name__ == "__main__":
    bootstrap()
    apply_baseline_migrations()
    print("BASELINE_MIGRATIONS_PASS; run atomicity probes, then apply_candidate_migration(), "
          "finalize_role_membership(), and verify_migration()")

