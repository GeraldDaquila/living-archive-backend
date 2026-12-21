# Gold Star migration 0003 isolated acceptance harness

This harness targets a **disposable PostgreSQL 18 database only**. Never point it at production. Candidate v13's SQL is preserved except for the ownership-separation correction in this revision: the SECURITY DEFINER functions remain owned by `gold_star_ledger_owner`, while the `public` schema and five protected tables transfer to `gold_star_ledger_schema_owner`. Both roles are constrained NOLOGIN, NOINHERIT roles.

## Required repository files

Run from a checkout of `GeraldDaquila/living-archive-backend`. The bootstrap reads canonical migrations 0001 and 0002 from the repository's `migrations/` directory. Candidate migration 0003 remains under `gold_star_acceptance_v17/migrations/` and is deliberately separate from the canonical migration directory.

## Runtime sequence

Install `psycopg[binary]>=3.2,<4` and `pytest`. Set the six connection URLs and five password variables described in `bootstrap_and_migrate.py`. `BOOTSTRAP_DATABASE_URL` must connect as the disposable database superuser. The other URLs must connect as their independently provisioned logins.

The sequence is deliberately split so the rollback probes run before candidate migration 0003:

```bash
python -c "from gold_star_acceptance_v17.bootstrap_and_migrate import bootstrap, apply_baseline_migrations; bootstrap(); apply_baseline_migrations()"
python gold_star_acceptance_v17/test_migration_atomicity.py
python -c "from gold_star_acceptance_v17.bootstrap_and_migrate import apply_candidate_migration; apply_candidate_migration()"
python -c "from gold_star_acceptance_v17.bootstrap_and_migrate import finalize_role_membership, verify_migration; finalize_role_membership(); verify_migration()"
python gold_star_acceptance_v17/verify_static_contract.py
pytest -q gold_star_acceptance_v17/test_worker_protocol.py
```

The first atomicity probe injects a division-by-zero immediately before COMMIT and compares catalog snapshots, including every public routine's owner, ACL, source, SECURITY DEFINER flag, configuration and return type. The second seeds a legacy claimed row and verifies fail-closed preflight rejection. Both run after 0001/0002 and before 0003.

## Ownership model

- `gold_star_ledger_owner` owns only the SECURITY DEFINER routines. It receives schema USAGE with grant option so registration can grant schema USAGE to worker logins. Its transient schema CREATE privilege is revoked by the migration.
- `gold_star_ledger_schema_owner` owns the `public` schema and the five protected ledger tables. It is NOLOGIN, non-elevated and NOINHERIT. PostgreSQL requires temporary database CREATE privileges during the schema/table ownership transfer; bootstrap grants these to the schema owner and migration executor, and finalization revokes both.
- `ledger_migration_executor` receives SET-only membership in both owner roles for the migration. The bootstrap revokes both memberships after migration and verifies that the executor owns neither the schema nor any protected table.
- The executor receives limited fixture privileges after migration (SELECT on the protected tables, INSERT on jobs, and UPDATE only on `lease_expires_at` and `available_at`) so the disposable worker tests can seed and inspect jobs. The column-level ACL mutation regression uses the disposable bootstrap superuser rather than granting the executor ownership.
- Worker, admin and recovery identities remain separate. Workers receive no direct ledger table access.

## Candidate identity and limitations

The candidate migration SHA-256 is emitted by the static verifier. Static checks do not substitute for PostgreSQL 18 runtime. The harness must pass both atomicity probes, migration ownership verification, and the complete worker protocol suite before this candidate can be considered accepted. Even a passing disposable-database workflow is not production cutover authorization.

