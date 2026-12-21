"""Static packaging and contract checks; not a substitute for PostgreSQL runtime."""
from __future__ import annotations

import hashlib
from pathlib import Path

ROOT = Path(__file__).resolve().parent
SQL = (ROOT / "migrations" / "0003_gold_star_authenticated_worker_claim_fencing.sql").read_text()
TESTS = (ROOT / "test_worker_protocol.py").read_text()
BOOTSTRAP = (ROOT / "bootstrap_and_migrate.py").read_text()
ATOMICITY = (ROOT / "test_migration_atomicity.py").read_text()

required_sql = {
    "transaction begins": "\nBEGIN;" in SQL[:500] or SQL.lstrip().startswith("BEGIN;"),
    "transaction commits": SQL.rstrip().endswith("COMMIT;"),
    "preflight rejects legacy claims": "legacy_claims_must_be_drained_before_migration_0003" in SQL,
    "executor role preflight": "migration_executor_must_own_public_schema" in SQL,
    "separate schema owner preflight": "gold_star_ledger_schema_owner" in SQL and "migration_executor_schema_owner_membership_not_least_privilege" in SQL,
    "schema owner database CREATE preflight": "schema_owner_requires_temporary_database_create" in SQL,
    "executor database CREATE preflight": "migration_executor_requires_temporary_database_create" in SQL,
    "legacy claim function ownership preflight": "migration_executor_must_own_legacy_claim_function" in SQL,
    "legacy completion function ownership preflight": "migration_executor_must_own_legacy_completion_function" in SQL,
    "no unsupported pg_has_role privilege mode": "SET WITH ADMIN OPTION" not in SQL,
    "worker identity from session_user": "WHERE rolname = session_user" in SQL,
    "claim uses skip locked": "FOR UPDATE SKIP LOCKED" in SQL,
    "generation increments": "claim_generation = job.claim_generation + 1" in SQL,
    "fresh token issued": "claim_token = gen_random_uuid()" in SQL,
    "completion checks generation": "current_job.claim_generation IS DISTINCT FROM p_claim_generation" in SQL,
    "completion checks token": "current_job.claim_token IS DISTINCT FROM p_claim_token" in SQL,
    "completion checks lease": "current_job.lease_expires_at <= clock_timestamp()" in SQL,
    "legacy worker identity overload removed": "DROP FUNCTION public.claim_gold_star_adjudication_jobs(UUID, INTEGER, INTEGER)" in SQL,
    "ACL normalization present": "normalize_function_acls" in SQL,
    "disable revokes active leases": "worker_disabled_claim_revoked" in SQL and "claim_token = NULL" in SQL,
    "disable revocation preserves constrained error class": "last_error_class = NULL" in SQL and "last_error_class = 'worker_disabled'" not in SQL,
    "auth helper serializes against disable": "FOR SHARE" in SQL,
    "worker receives schema usage": "GRANT USAGE ON SCHEMA public TO %I" in SQL,
    "definer can grant schema usage": "GRANT USAGE ON SCHEMA public TO gold_star_ledger_owner WITH GRANT OPTION" in SQL,
    "definer can read inserted event keys": "GRANT SELECT, INSERT ON TABLE public.gold_star_adjudication_events TO gold_star_ledger_owner" in SQL,
    "function owner and schema owner separated": "ALTER FUNCTION public.claim_gold_star_adjudication_jobs(INTEGER, INTEGER) OWNER TO gold_star_ledger_owner" in SQL and "ALTER SCHEMA public OWNER TO gold_star_ledger_schema_owner" in SQL,
    "all five protected tables transferred": all(f"OWNER TO gold_star_ledger_schema_owner" in SQL for f in ["gold_star_adjudication_jobs", "gold_star_adjudication_events", "gold_star_adjudication_results", "provider_capacity_reservations", "gold_star_worker_principals"]),
    "security definer search paths exclude writable public schema": "SET search_path = pg_catalog, public" not in SQL and SQL.count("SET search_path = pg_catalog") == 6,
    "column-level privilege checks at authentication": "has_column_privilege(session_user, relation.oid, attribute.attnum" in SQL,
    "column-level privilege checks at registration": "has_column_privilege(p_database_role::text, relation.oid, attribute.attnum" in SQL,
    "admin/recovery roles separated": "TO gold_star_ledger_recovery" in SQL and "TO gold_star_ledger_admin" in SQL,
}
required_tests = {
    "named column assertions": 'row["claim_generation"]' in TESTS and 'row["claim_token"]' in TESTS,
    "lease recovery test": "test_expired_claim_is_recovered" in TESTS,
    "stale completion side-effect assertion": "result_count == 0" in TESTS,
    "worker/admin separation": "test_worker_cannot_execute_admin_or_recovery_functions" in TESTS,
    "column-level grant regression": "test_worker_column_level_table_grant_is_rejected_on_next_authentication" in TESTS,
    "disable active-claim regression": "test_disabling_worker_revokes_active_claim" in TESTS,
    "admin/recovery separation": "test_admin_and_recovery_roles_are_separated" in TESTS,
    "legacy named-role ACL residue regression": "test_legacy_named_role_acl_residue_is_removed" in TESTS,
    "post-registration role-membership mutation regression": "test_post_registration_role_membership_invalidates_worker_authentication" in TESTS,
    "column ACL mutation uses DBA fixture connection": 'url("BOOTSTRAP_DATABASE_URL")' in TESTS,
    "test fixtures isolate preexisting queued jobs": "def isolate_preexisting_queued_jobs()" in TESTS and "SET available_at = 'infinity'" in TESTS,
    "disable-versus-completion concurrency regression": "test_disable_waits_for_inflight_completion" in TESTS,
    "concurrency test verifies exact PostgreSQL blocker": "pg_blocking_pids(activity.pid)" in TESTS and "worker_pid in wait_state[3]" in TESTS and "observed_expected_blocker" in TESTS,
    "concurrency failure path releases worker transaction": "finally:\n                # Always release the worker" in TESTS and "worker_conn.commit()" in TESTS,
}
required_bootstrap = {
    "uses canonical 0001 and 0002": '"0001_gold_star_adjudication_ledger.sql"' in BOOTSTRAP and '"0002_gold_star_queue_operations.sql"' in BOOTSTRAP,
    "verifies function signatures": "pg_get_function_identity_arguments" in BOOTSTRAP,
    "removes temporary function-owner membership": "REVOKE gold_star_ledger_owner FROM ledger_migration_executor" in BOOTSTRAP,
    "removes temporary schema-owner membership": "REVOKE gold_star_ledger_schema_owner FROM ledger_migration_executor" in BOOTSTRAP,
    "verifies all six definer function owners": "function_owners != 6" in BOOTSTRAP,
    "temporary database CREATE granted and revoked": "GRANT CREATE ON DATABASE" in BOOTSTRAP and "REVOKE CREATE ON DATABASE" in BOOTSTRAP,
    "bootstrap provisions schema owner": '"gold_star_ledger_schema_owner"' in BOOTSTRAP,
    "bootstrap stages baseline and candidate": "def apply_baseline_migrations()" in BOOTSTRAP and "def apply_candidate_migration()" in BOOTSTRAP,
    "provisions hostile post-registration membership role": "gold_star_worker_extra" in BOOTSTRAP,
    "seeds legacy named-role ACL residue": "GRANT EXECUTE ON FUNCTION public.recover_expired_gold_star_adjudication_leases()" in BOOTSTRAP and "TO ledger_worker_a, ledger_worker_b, ledger_admin_login" in BOOTSTRAP,
}

required_atomicity = {
    "injected failure before commit": '"SELECT 1 / 0;\\nCOMMIT;"' in ATOMICITY,
    "catalog snapshot compared after rollback": "after == before" in ATOMICITY,
    "schema and table ACLs included in rollback snapshot": "schema_state" in ATOMICITY and "table_acls" in ATOMICITY,
    "all public routines included in rollback snapshot": "WHERE n.nspname='public'" in ATOMICITY and "p.prosecdef" in ATOMICITY and "p.proconfig" in ATOMICITY,
    "role membership included in rollback snapshot": "memberships" in ATOMICITY,
    "legacy active-claim preflight probe": "probe_legacy_claim_preflight" in ATOMICITY,
    "preflight failure reason asserted": "legacy_claims_must_be_drained_before_migration_0003" in ATOMICITY,
}
all_checks = {**required_sql, **required_tests, **required_bootstrap, **required_atomicity}
failed = [name for name, ok in all_checks.items() if not ok]
for name, ok in all_checks.items():
    print(("PASS" if ok else "FAIL") + "  " + name)
if failed:
    raise SystemExit(f"{len(failed)} static contract checks failed")

migration_path = ROOT / "migrations" / "0003_gold_star_authenticated_worker_claim_fencing.sql"
print("MIGRATION_SHA256=" + hashlib.sha256(migration_path.read_bytes()).hexdigest())
print(f"STATIC_CONTRACT_PASS={len(all_checks)}/{len(all_checks)}")

