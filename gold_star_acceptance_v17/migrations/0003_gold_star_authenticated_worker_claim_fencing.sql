-- Gold Star authenticated worker claims and fencing, migration 0003.
-- Candidate v13: reject table-level and column-level ledger grants at registration and every worker authentication.
-- Fail closed if any legacy claim is still active. No production credentials or
-- worker roles are created by this migration; role mapping is an admin operation.
BEGIN;

DO $preflight$
BEGIN
    IF EXISTS (
        SELECT 1
        FROM public.gold_star_adjudication_jobs
        WHERE adjudication_state = 'claimed'
    ) THEN
        RAISE EXCEPTION 'legacy_claims_must_be_drained_before_migration_0003';
    END IF;
END;
$preflight$;

-- Reserved roles are provisioned by the DBA before this migration.
-- This avoids CREATEROLE creator-membership side effects and keeps role
-- administration separate from schema/function migration privileges.
DO $role_preflight$
DECLARE
    executor_name NAME := session_user::name;
    owner_oid OID;
    schema_owner_oid OID;
    admin_oid OID;
    recovery_oid OID;
    role_record pg_catalog.pg_roles%ROWTYPE;
BEGIN
    IF session_user IS DISTINCT FROM current_user THEN
        RAISE EXCEPTION 'migration_must_run_without_set_role';
    END IF;

    SELECT oid INTO owner_oid FROM pg_catalog.pg_roles
     WHERE rolname = 'gold_star_ledger_owner' AND NOT rolcanlogin
       AND NOT rolsuper AND NOT rolcreatedb AND NOT rolcreaterole
       AND NOT rolreplication AND NOT rolbypassrls AND NOT rolinherit;
    IF owner_oid IS NULL THEN
        RAISE EXCEPTION 'dba_preprovisioned_owner_role_missing_or_invalid';
    END IF;

    SELECT oid INTO schema_owner_oid FROM pg_catalog.pg_roles
     WHERE rolname = 'gold_star_ledger_schema_owner' AND NOT rolcanlogin
       AND NOT rolsuper AND NOT rolcreatedb AND NOT rolcreaterole
       AND NOT rolreplication AND NOT rolbypassrls AND NOT rolinherit;
    IF schema_owner_oid IS NULL THEN
        RAISE EXCEPTION 'dba_preprovisioned_schema_owner_role_missing_or_invalid';
    END IF;
    IF NOT pg_catalog.has_database_privilege(
        'gold_star_ledger_schema_owner', pg_catalog.current_database(), 'CREATE'
    ) THEN
        RAISE EXCEPTION 'schema_owner_requires_temporary_database_create';
    END IF;
    IF NOT pg_catalog.has_database_privilege(
        session_user, pg_catalog.current_database(), 'CREATE'
    ) THEN
        RAISE EXCEPTION 'migration_executor_requires_temporary_database_create';
    END IF;

    SELECT oid INTO admin_oid FROM pg_catalog.pg_roles
     WHERE rolname = 'gold_star_ledger_admin' AND NOT rolcanlogin
       AND NOT rolsuper AND NOT rolcreatedb AND NOT rolcreaterole
       AND NOT rolreplication AND NOT rolbypassrls AND NOT rolinherit;
    IF admin_oid IS NULL THEN
        RAISE EXCEPTION 'dba_preprovisioned_admin_role_missing_or_invalid';
    END IF;

    SELECT oid INTO recovery_oid FROM pg_catalog.pg_roles
     WHERE rolname = 'gold_star_ledger_recovery' AND NOT rolcanlogin
       AND NOT rolsuper AND NOT rolcreatedb AND NOT rolcreaterole
       AND NOT rolreplication AND NOT rolbypassrls AND NOT rolinherit;
    IF recovery_oid IS NULL THEN
        RAISE EXCEPTION 'dba_preprovisioned_recovery_role_missing_or_invalid';
    END IF;

    -- Executor must be able to SET ROLE to the owner for ALTER FUNCTION OWNER,
    -- but must not administer or inherit any reserved role.
    IF NOT EXISTS (
        SELECT 1
          FROM pg_catalog.pg_auth_members membership
          JOIN pg_catalog.pg_roles executor_role ON executor_role.oid = membership.member
         WHERE executor_role.rolname = executor_name
           AND membership.roleid = owner_oid
           AND membership.admin_option = FALSE
           AND membership.inherit_option = FALSE
           AND membership.set_option = TRUE
    ) OR NOT pg_catalog.pg_has_role(executor_name, owner_oid, 'SET')
       OR pg_catalog.pg_has_role(executor_name, owner_oid, 'USAGE') THEN
        RAISE EXCEPTION 'migration_executor_owner_membership_not_least_privilege';
    END IF;
    IF NOT EXISTS (
        SELECT 1
          FROM pg_catalog.pg_auth_members membership
          JOIN pg_catalog.pg_roles executor_role ON executor_role.oid = membership.member
         WHERE executor_role.rolname = executor_name
           AND membership.roleid = schema_owner_oid
           AND membership.admin_option = FALSE
           AND membership.inherit_option = FALSE
           AND membership.set_option = TRUE
    ) OR NOT pg_catalog.pg_has_role(executor_name, schema_owner_oid, 'SET')
       OR pg_catalog.pg_has_role(executor_name, schema_owner_oid, 'USAGE') THEN
        RAISE EXCEPTION 'migration_executor_schema_owner_membership_not_least_privilege';
    END IF;
    IF pg_catalog.pg_has_role(executor_name, admin_oid, 'MEMBER')
       OR pg_catalog.pg_has_role(executor_name, recovery_oid, 'MEMBER') THEN
        RAISE EXCEPTION 'migration_executor_has_reserved_admin_or_recovery_membership';
    END IF;
    -- ADMIN FALSE was verified directly from pg_auth_members above.
    -- pg_has_role accepts MEMBER, USAGE, and SET; it has no ADMIN privilege mode.

    -- Existing schema objects must be directly owned by the executor because
    -- the migration deliberately does not SET ROLE during GRANT/CREATE steps.
    -- The migration intentionally does not SET ROLE. Therefore the executor
    -- must itself own the public schema, the existing ledger tables, and the
    -- legacy recovery routine. Mere SET ROLE membership is not sufficient for
    -- GRANT, CREATE OR REPLACE, or schema object creation while INHERIT is false.
    IF NOT EXISTS (
        SELECT 1
          FROM pg_catalog.pg_namespace namespace
         WHERE namespace.nspname = 'public'
           AND namespace.nspowner = (
               SELECT oid FROM pg_catalog.pg_roles WHERE rolname = session_user
           )
    ) THEN
        RAISE EXCEPTION 'migration_executor_must_own_public_schema';
    END IF;

    IF EXISTS (
        SELECT 1
          FROM pg_catalog.pg_class relation
          JOIN pg_catalog.pg_namespace namespace ON namespace.oid = relation.relnamespace
         WHERE namespace.nspname = 'public'
           AND relation.relname IN (
               'gold_star_adjudication_jobs',
               'gold_star_adjudication_events',
               'gold_star_adjudication_results',
               'provider_capacity_reservations'
           )
           AND relation.relowner <> (
               SELECT oid FROM pg_catalog.pg_roles WHERE rolname = session_user
           )
    ) THEN
        RAISE EXCEPTION 'migration_executor_must_own_existing_ledger_tables';
    END IF;

    IF NOT EXISTS (
        SELECT 1
          FROM pg_catalog.pg_proc routine
          JOIN pg_catalog.pg_namespace namespace ON namespace.oid = routine.pronamespace
         WHERE namespace.nspname = 'public'
           AND routine.proname = 'recover_expired_gold_star_adjudication_leases'
           AND pg_catalog.pg_get_function_identity_arguments(routine.oid) = ''
           AND routine.proowner = (
               SELECT oid FROM pg_catalog.pg_roles WHERE rolname = session_user
           )
    ) THEN
        RAISE EXCEPTION 'migration_executor_must_own_legacy_recovery_function';
    END IF;

    -- Verify ownership of legacy overloads before the migration drops them.
    IF NOT EXISTS (
        SELECT 1
          FROM pg_catalog.pg_proc routine
          JOIN pg_catalog.pg_namespace namespace ON namespace.oid = routine.pronamespace
         WHERE namespace.nspname = 'public'
           AND routine.proname = 'claim_gold_star_adjudication_jobs'
           AND pg_catalog.pg_get_function_identity_arguments(routine.oid) =
               'p_worker_id uuid, p_limit integer, p_lease_seconds integer'
           AND routine.proowner = (
               SELECT oid FROM pg_catalog.pg_roles WHERE rolname = session_user
           )
    ) THEN
        RAISE EXCEPTION 'migration_executor_must_own_legacy_claim_function';
    END IF;

    IF NOT EXISTS (
        SELECT 1
          FROM pg_catalog.pg_proc routine
          JOIN pg_catalog.pg_namespace namespace ON namespace.oid = routine.pronamespace
         WHERE namespace.nspname = 'public'
           AND routine.proname = 'complete_gold_star_adjudication_job'
           AND routine.pronargs = 15
           AND routine.proowner = (
               SELECT oid FROM pg_catalog.pg_roles WHERE rolname = session_user
           )
    ) THEN
        RAISE EXCEPTION 'migration_executor_must_own_legacy_completion_function';
    END IF;

    -- The executor must not possess elevated login attributes.
    SELECT * INTO role_record FROM pg_catalog.pg_roles WHERE rolname = executor_name;
    IF NOT FOUND OR role_record.rolsuper OR role_record.rolcreatedb
       OR role_record.rolcreaterole OR role_record.rolreplication
       OR role_record.rolbypassrls THEN
        RAISE EXCEPTION 'migration_executor_has_elevated_role_attributes';
    END IF;
END;
$role_preflight$;

ALTER TABLE public.gold_star_adjudication_jobs
    ADD COLUMN claim_generation BIGINT NOT NULL DEFAULT 0,
    ADD COLUMN claim_token UUID,
    ADD COLUMN claim_token_issued_at TIMESTAMPTZ;

ALTER TABLE public.gold_star_adjudication_jobs
    ADD CONSTRAINT gold_star_claim_token_state_check
    CHECK (
        (adjudication_state = 'claimed' AND claim_token IS NOT NULL
            AND claim_token_issued_at IS NOT NULL AND claim_generation > 0)
        OR (adjudication_state <> 'claimed' AND claim_token IS NULL
            AND claim_token_issued_at IS NULL)
    );

CREATE TABLE public.gold_star_worker_principals (
    database_role NAME PRIMARY KEY,
    worker_id UUID NOT NULL UNIQUE,
    enabled BOOLEAN NOT NULL DEFAULT TRUE,
    created_at TIMESTAMPTZ NOT NULL DEFAULT clock_timestamp(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT clock_timestamp(),
    CONSTRAINT gold_star_worker_role_nonblank CHECK (length(database_role::text) BETWEEN 1 AND 63)
);

REVOKE ALL ON TABLE public.gold_star_worker_principals FROM PUBLIC;
-- PostgreSQL requires the new function owner to have CREATE on its schema.
-- The owner is NOLOGIN and cannot be assumed by worker principals.
GRANT USAGE ON SCHEMA public TO gold_star_ledger_owner WITH GRANT OPTION;
GRANT CREATE ON SCHEMA public TO gold_star_ledger_owner;
GRANT SELECT, INSERT, UPDATE ON TABLE public.gold_star_worker_principals TO gold_star_ledger_owner;
GRANT SELECT, UPDATE ON TABLE public.gold_star_adjudication_jobs TO gold_star_ledger_owner;
GRANT SELECT, INSERT ON TABLE public.gold_star_adjudication_events TO gold_star_ledger_owner;
GRANT INSERT ON TABLE public.gold_star_adjudication_results TO gold_star_ledger_owner;

-- A worker login must be a direct, non-inheriting login principal. This prevents
-- accidental privilege inheritance from a broader application/admin role.
-- Keep lease recovery compatible with the new token invariant. Recovery clears
-- the active token while preserving claim_generation as a monotonic fence.
CREATE OR REPLACE FUNCTION public.recover_expired_gold_star_adjudication_leases()
RETURNS INTEGER
LANGUAGE plpgsql
SECURITY DEFINER
SET search_path = pg_catalog
AS $recover$
DECLARE
    recovered_count INTEGER;
BEGIN
    WITH expired AS (
        SELECT job_id, worker_id
          FROM public.gold_star_adjudication_jobs
         WHERE adjudication_state = 'claimed'
           AND lease_expires_at <= clock_timestamp()
         ORDER BY lease_expires_at, job_id
         FOR UPDATE SKIP LOCKED
    ), reset AS (
        UPDATE public.gold_star_adjudication_jobs AS job
           SET adjudication_state = CASE
                   WHEN job.attempt_count >= 3 THEN 'retry_exhausted'
                   ELSE 'queued'
               END,
               available_at = CASE
                   WHEN job.attempt_count >= 3 THEN job.available_at
                   ELSE clock_timestamp() + make_interval(secs => 15 * job.attempt_count)
               END,
               claimed_at = NULL,
               lease_expires_at = NULL,
               worker_id = NULL,
               claim_token = NULL,
               claim_token_issued_at = NULL,
               completed_at = CASE
                   WHEN job.attempt_count >= 3 THEN clock_timestamp()
                   ELSE NULL
               END,
               updated_at = clock_timestamp(),
               last_error_class = 'timeout'
          FROM expired
         WHERE job.job_id = expired.job_id
        RETURNING job.job_id, job.adjudication_state
    ), logged AS (
        INSERT INTO public.gold_star_adjudication_events (
            event_id, job_id, previous_state, new_state, reason_code, worker_token, occurred_at
        )
        SELECT gen_random_uuid(), reset.job_id, 'claimed', reset.adjudication_state,
               CASE WHEN reset.adjudication_state = 'queued'
                    THEN 'lease_expired_requeued'
                    ELSE 'lease_expired_retry_exhausted'
               END,
               expired.worker_id, clock_timestamp()
          FROM reset JOIN expired USING (job_id)
        RETURNING job_id
    )
    SELECT count(*)::INTEGER INTO recovered_count FROM logged;
    RETURN recovered_count;
END;
$recover$;

-- Revalidate the login principal on every claim and completion. Registration is
-- not a permanent trust grant: later role-attribute, membership, or direct table
-- privilege changes must disable the worker protocol immediately.
CREATE OR REPLACE FUNCTION public.gold_star_authenticated_worker_id()
RETURNS UUID
LANGUAGE plpgsql
SECURITY DEFINER
SET search_path = pg_catalog
AS $authenticate$
DECLARE
    role_record pg_catalog.pg_roles%ROWTYPE;
    mapped_worker_id UUID;
BEGIN
    SELECT * INTO role_record
      FROM pg_catalog.pg_roles
     WHERE rolname = session_user;
    IF NOT FOUND OR NOT role_record.rolcanlogin OR role_record.rolsuper
       OR role_record.rolcreatedb OR role_record.rolcreaterole
       OR role_record.rolreplication OR role_record.rolbypassrls
       OR role_record.rolinherit
       OR pg_catalog.has_schema_privilege(session_user, 'public', 'CREATE') THEN
        RAISE EXCEPTION 'worker_database_identity_not_authorized';
    END IF;

    IF EXISTS (
        SELECT 1 FROM pg_catalog.pg_roles granted_role
         WHERE granted_role.oid <> role_record.oid
           AND pg_catalog.pg_has_role(session_user, granted_role.oid, 'MEMBER')
    ) THEN
        RAISE EXCEPTION 'worker_database_identity_not_authorized';
    END IF;

    IF EXISTS (
        SELECT 1
          FROM (VALUES
            ('public.gold_star_adjudication_jobs'),
            ('public.gold_star_adjudication_events'),
            ('public.gold_star_adjudication_results'),
            ('public.provider_capacity_reservations'),
            ('public.gold_star_worker_principals')
          ) AS ledger_table(table_name)
         WHERE pg_catalog.has_table_privilege(session_user, table_name, 'SELECT')
            OR pg_catalog.has_table_privilege(session_user, table_name, 'INSERT')
            OR pg_catalog.has_table_privilege(session_user, table_name, 'UPDATE')
            OR pg_catalog.has_table_privilege(session_user, table_name, 'DELETE')
            OR pg_catalog.has_table_privilege(session_user, table_name, 'TRUNCATE')
            OR pg_catalog.has_table_privilege(session_user, table_name, 'REFERENCES')
            OR pg_catalog.has_table_privilege(session_user, table_name, 'TRIGGER')
            OR pg_catalog.has_table_privilege(session_user, table_name, 'MAINTAIN')
    ) THEN
        RAISE EXCEPTION 'worker_database_identity_not_authorized';
    END IF;

    -- Table-level privilege checks do not detect column-level grants. Inspect
    -- every live column on every ledger table so a later column grant also
    -- invalidates an already-registered worker at its next authentication.
    IF EXISTS (
        SELECT 1
          FROM pg_catalog.pg_class relation
          JOIN pg_catalog.pg_namespace namespace ON namespace.oid = relation.relnamespace
          JOIN pg_catalog.pg_attribute attribute ON attribute.attrelid = relation.oid
         WHERE namespace.nspname = 'public'
           AND relation.relname IN (
               'gold_star_adjudication_jobs',
               'gold_star_adjudication_events',
               'gold_star_adjudication_results',
               'provider_capacity_reservations',
               'gold_star_worker_principals'
           )
           AND attribute.attnum > 0 AND NOT attribute.attisdropped
           AND (
               pg_catalog.has_column_privilege(session_user, relation.oid, attribute.attnum, 'SELECT')
               OR pg_catalog.has_column_privilege(session_user, relation.oid, attribute.attnum, 'INSERT')
               OR pg_catalog.has_column_privilege(session_user, relation.oid, attribute.attnum, 'UPDATE')
               OR pg_catalog.has_column_privilege(session_user, relation.oid, attribute.attnum, 'REFERENCES')
           )
    ) THEN
        RAISE EXCEPTION 'worker_database_identity_not_authorized';
    END IF;

    -- Hold a shared row lock through the caller's transaction. Disable and
    -- re-registration update this mapping row, so they serialize against any
    -- in-flight claim or completion that has already authenticated.
    SELECT worker_id INTO mapped_worker_id
      FROM public.gold_star_worker_principals
     WHERE database_role = session_user::name AND enabled = TRUE
     FOR SHARE;
    IF mapped_worker_id IS NULL THEN
        RAISE EXCEPTION 'worker_database_identity_not_authorized';
    END IF;
    RETURN mapped_worker_id;
END;
$authenticate$;

CREATE OR REPLACE FUNCTION public.gold_star_register_worker_principal(
    p_database_role NAME,
    p_worker_id UUID
)
RETURNS VOID
LANGUAGE plpgsql
SECURITY DEFINER
SET search_path = pg_catalog
AS $register$
DECLARE
    role_record pg_catalog.pg_roles%ROWTYPE;
    existing_worker_id UUID;
BEGIN
    IF p_database_role IS NULL OR p_worker_id IS NULL THEN
        RAISE EXCEPTION 'worker_principal_fields_required';
    END IF;

    SELECT * INTO role_record
    FROM pg_catalog.pg_roles
    WHERE rolname = p_database_role::text;

    IF NOT FOUND OR NOT role_record.rolcanlogin OR role_record.rolsuper
       OR role_record.rolcreatedb OR role_record.rolcreaterole
       OR role_record.rolreplication OR role_record.rolbypassrls
       OR role_record.rolinherit
       OR pg_catalog.has_schema_privilege(p_database_role::text, 'public', 'CREATE') THEN
        RAISE EXCEPTION 'worker_database_role_not_least_privilege';
    END IF;

    IF EXISTS (
        SELECT 1
          FROM pg_catalog.pg_roles granted_role
         WHERE granted_role.oid <> role_record.oid
           AND pg_catalog.pg_has_role(p_database_role::text, granted_role.oid, 'MEMBER')
    ) THEN
        RAISE EXCEPTION 'worker_database_role_has_role_membership';
    END IF;

    IF EXISTS (
        SELECT 1
        FROM (VALUES
            ('public.gold_star_adjudication_jobs'),
            ('public.gold_star_adjudication_events'),
            ('public.gold_star_adjudication_results'),
            ('public.provider_capacity_reservations'),
            ('public.gold_star_worker_principals')
        ) AS ledger_table(table_name)
        WHERE has_table_privilege(p_database_role::text, table_name, 'SELECT')
           OR has_table_privilege(p_database_role::text, table_name, 'INSERT')
           OR has_table_privilege(p_database_role::text, table_name, 'UPDATE')
           OR has_table_privilege(p_database_role::text, table_name, 'DELETE')
           OR has_table_privilege(p_database_role::text, table_name, 'TRUNCATE')
           OR has_table_privilege(p_database_role::text, table_name, 'REFERENCES')
           OR has_table_privilege(p_database_role::text, table_name, 'TRIGGER')
           OR has_table_privilege(p_database_role::text, table_name, 'MAINTAIN')
    ) THEN
        RAISE EXCEPTION 'worker_database_role_has_direct_ledger_privileges';
    END IF;

    -- Reject column-level grants as well as table-level grants at registration.
    IF EXISTS (
        SELECT 1
          FROM pg_catalog.pg_class relation
          JOIN pg_catalog.pg_namespace namespace ON namespace.oid = relation.relnamespace
          JOIN pg_catalog.pg_attribute attribute ON attribute.attrelid = relation.oid
         WHERE namespace.nspname = 'public'
           AND relation.relname IN (
               'gold_star_adjudication_jobs',
               'gold_star_adjudication_events',
               'gold_star_adjudication_results',
               'provider_capacity_reservations',
               'gold_star_worker_principals'
           )
           AND attribute.attnum > 0 AND NOT attribute.attisdropped
           AND (
               pg_catalog.has_column_privilege(p_database_role::text, relation.oid, attribute.attnum, 'SELECT')
               OR pg_catalog.has_column_privilege(p_database_role::text, relation.oid, attribute.attnum, 'INSERT')
               OR pg_catalog.has_column_privilege(p_database_role::text, relation.oid, attribute.attnum, 'UPDATE')
               OR pg_catalog.has_column_privilege(p_database_role::text, relation.oid, attribute.attnum, 'REFERENCES')
           )
    ) THEN
        RAISE EXCEPTION 'worker_database_role_has_column_level_ledger_privileges';
    END IF;

    SELECT worker_id INTO existing_worker_id
      FROM public.gold_star_worker_principals
     WHERE database_role = p_database_role
     FOR UPDATE;

    IF existing_worker_id IS NOT NULL
       AND existing_worker_id IS DISTINCT FROM p_worker_id
       AND EXISTS (
           SELECT 1 FROM public.gold_star_adjudication_jobs
            WHERE worker_id = existing_worker_id
              AND adjudication_state = 'claimed'
       ) THEN
        RAISE EXCEPTION 'worker_identity_change_requires_claim_drain';
    END IF;

    INSERT INTO public.gold_star_worker_principals(database_role, worker_id, enabled)
    VALUES (p_database_role, p_worker_id, TRUE)
    ON CONFLICT (database_role) DO UPDATE
       SET worker_id = EXCLUDED.worker_id,
           enabled = TRUE,
           updated_at = clock_timestamp();

    EXECUTE format('GRANT USAGE ON SCHEMA public TO %I', p_database_role);
    EXECUTE format(
        'GRANT EXECUTE ON FUNCTION public.claim_gold_star_adjudication_jobs(INTEGER, INTEGER) TO %I',
        p_database_role
    );
    EXECUTE format(
        'GRANT EXECUTE ON FUNCTION public.complete_gold_star_adjudication_job(UUID, BIGINT, UUID, UUID, TEXT, TEXT, TEXT[], TEXT[], TEXT[], JSONB, TEXT[], TEXT[], TEXT[], BOOLEAN, TEXT, TEXT) TO %I',
        p_database_role
    );
END;
$register$;

CREATE OR REPLACE FUNCTION public.gold_star_disable_worker_principal(p_database_role NAME)
RETURNS BOOLEAN
LANGUAGE plpgsql
SECURITY DEFINER
SET search_path = pg_catalog
AS $disable$
DECLARE
    changed INTEGER;
    disabled_worker_id UUID;
BEGIN
    -- This update waits for any worker transaction holding FOR SHARE in the
    -- authentication helper. Once it commits, no new operation can authenticate.
    UPDATE public.gold_star_worker_principals
       SET enabled = FALSE, updated_at = clock_timestamp()
     WHERE database_role = p_database_role AND enabled = TRUE
     RETURNING worker_id INTO disabled_worker_id;
    GET DIAGNOSTICS changed = ROW_COUNT;
    IF changed = 1 THEN
        -- Revoke every outstanding lease, clear its token, and preserve the
        -- monotonic generation so re-registration cannot revive old claims.
        WITH revoked AS (
            UPDATE public.gold_star_adjudication_jobs AS job
               SET adjudication_state = CASE
                       WHEN job.attempt_count >= 3 THEN 'retry_exhausted'
                       ELSE 'queued'
                   END,
                   available_at = CASE
                       WHEN job.attempt_count >= 3 THEN job.available_at
                       ELSE clock_timestamp()
                   END,
                   claimed_at = NULL,
                   lease_expires_at = NULL,
                   worker_id = NULL,
                   claim_token = NULL,
                   claim_token_issued_at = NULL,
                   completed_at = CASE
                       WHEN job.attempt_count >= 3 THEN clock_timestamp()
                       ELSE NULL
                   END,
                   updated_at = clock_timestamp(),
                   last_error_class = 'worker_disabled'
             WHERE job.worker_id = disabled_worker_id
               AND job.adjudication_state = 'claimed'
            RETURNING job.job_id, job.adjudication_state
        )
        INSERT INTO public.gold_star_adjudication_events (
            event_id, job_id, previous_state, new_state, reason_code,
            worker_token, occurred_at
        )
        SELECT gen_random_uuid(), revoked.job_id, 'claimed', revoked.adjudication_state,
               'worker_disabled_claim_revoked', disabled_worker_id, clock_timestamp()
          FROM revoked;

        EXECUTE format(
            'REVOKE EXECUTE ON FUNCTION public.claim_gold_star_adjudication_jobs(INTEGER, INTEGER) FROM %I',
            p_database_role
        );
        EXECUTE format(
            'REVOKE EXECUTE ON FUNCTION public.complete_gold_star_adjudication_job(UUID, BIGINT, UUID, UUID, TEXT, TEXT, TEXT[], TEXT[], TEXT[], JSONB, TEXT[], TEXT[], TEXT[], BOOLEAN, TEXT, TEXT) FROM %I',
            p_database_role
        );
    END IF;
    RETURN changed = 1;
END;
$disable$;

-- Remove the caller-supplied worker identity protocol. A legacy function must
-- not remain executable alongside the fenced protocol.
DROP FUNCTION public.claim_gold_star_adjudication_jobs(UUID, INTEGER, INTEGER);
DROP FUNCTION public.complete_gold_star_adjudication_job(
    UUID, UUID, UUID, TEXT, TEXT, TEXT[], TEXT[], TEXT[], JSONB,
    TEXT[], TEXT[], TEXT[], BOOLEAN, TEXT, TEXT
);

CREATE FUNCTION public.claim_gold_star_adjudication_jobs(
    p_limit INTEGER DEFAULT 1,
    p_lease_seconds INTEGER DEFAULT 120
)
RETURNS SETOF public.gold_star_adjudication_jobs
LANGUAGE plpgsql
SECURITY DEFINER
SET search_path = pg_catalog
AS $claim$
DECLARE
    authenticated_worker_id UUID;
BEGIN
    authenticated_worker_id := public.gold_star_authenticated_worker_id();
    IF p_limit IS NULL OR p_limit < 1 OR p_limit > 8 THEN
        RAISE EXCEPTION 'claim_limit_out_of_range';
    END IF;
    IF p_lease_seconds IS NULL OR p_lease_seconds < 10 OR p_lease_seconds > 900 THEN
        RAISE EXCEPTION 'lease_seconds_out_of_range';
    END IF;

    RETURN QUERY
    WITH picked AS (
        SELECT job_id
          FROM public.gold_star_adjudication_jobs
         WHERE adjudication_state = 'queued'
           AND available_at <= clock_timestamp()
           AND attempt_count < 3
         ORDER BY available_at, created_at, job_id
         FOR UPDATE SKIP LOCKED
         LIMIT p_limit
    ), claimed AS (
        UPDATE public.gold_star_adjudication_jobs AS job
           SET adjudication_state = 'claimed',
               attempt_count = job.attempt_count + 1,
               claimed_at = clock_timestamp(),
               lease_expires_at = clock_timestamp() + make_interval(secs => p_lease_seconds),
               updated_at = clock_timestamp(),
               worker_id = authenticated_worker_id,
               claim_generation = job.claim_generation + 1,
               claim_token = gen_random_uuid(),
               claim_token_issued_at = clock_timestamp()
          FROM picked
         WHERE job.job_id = picked.job_id
        RETURNING job.*
    ), logged AS (
        INSERT INTO public.gold_star_adjudication_events (
            event_id, job_id, previous_state, new_state, reason_code, worker_token, occurred_at
        )
        SELECT gen_random_uuid(), job_id, 'queued', 'claimed',
               'worker_claimed', authenticated_worker_id, clock_timestamp()
          FROM claimed
        RETURNING job_id
    )
    SELECT claimed.* FROM claimed JOIN logged USING (job_id);
END;
$claim$;

CREATE FUNCTION public.complete_gold_star_adjudication_job(
    p_job_id UUID,
    p_claim_generation BIGINT,
    p_claim_token UUID,
    p_result_id UUID,
    p_result_version TEXT,
    p_disposition TEXT,
    p_selected_candidate_ids TEXT[] DEFAULT '{}',
    p_rejected_candidate_ids TEXT[] DEFAULT '{}',
    p_abstained_candidate_ids TEXT[] DEFAULT '{}',
    p_reason_codes JSONB DEFAULT '{}'::jsonb,
    p_applicability_conditions TEXT[] DEFAULT '{}',
    p_abstention_boundaries TEXT[] DEFAULT '{}',
    p_evidence_refs TEXT[] DEFAULT '{}',
    p_insufficient_evidence BOOLEAN DEFAULT FALSE,
    p_adjudicator_provider TEXT DEFAULT 'unknown',
    p_adjudicator_model TEXT DEFAULT 'unknown'
)
RETURNS BOOLEAN
LANGUAGE plpgsql
SECURITY DEFINER
SET search_path = pg_catalog
AS $complete$
DECLARE
    current_job public.gold_star_adjudication_jobs%ROWTYPE;
    authenticated_worker_id UUID;
BEGIN
    authenticated_worker_id := public.gold_star_authenticated_worker_id();

    SELECT * INTO current_job
      FROM public.gold_star_adjudication_jobs
     WHERE job_id = p_job_id
     FOR UPDATE;

    IF NOT FOUND
       OR current_job.adjudication_state <> 'claimed'
       OR current_job.worker_id IS DISTINCT FROM authenticated_worker_id
       OR current_job.claim_generation IS DISTINCT FROM p_claim_generation
       OR current_job.claim_token IS DISTINCT FROM p_claim_token
       OR current_job.lease_expires_at <= clock_timestamp() THEN
        RAISE EXCEPTION 'job_claim_fence_rejected';
    END IF;

    IF p_disposition IS NULL OR p_disposition NOT IN (
        'adjudicated_selected', 'adjudicated_rejected',
        'abstained_insufficient_evidence', 'human_review_required'
    ) THEN
        RAISE EXCEPTION 'invalid_adjudication_disposition';
    END IF;
    IF COALESCE(p_selected_candidate_ids, '{}') && COALESCE(p_rejected_candidate_ids, '{}')
       OR COALESCE(p_selected_candidate_ids, '{}') && COALESCE(p_abstained_candidate_ids, '{}')
       OR COALESCE(p_rejected_candidate_ids, '{}') && COALESCE(p_abstained_candidate_ids, '{}') THEN
        RAISE EXCEPTION 'candidate_dispositions_overlap';
    END IF;
    IF NOT COALESCE(p_selected_candidate_ids, '{}') <@ current_job.candidate_ids
       OR NOT COALESCE(p_rejected_candidate_ids, '{}') <@ current_job.candidate_ids
       OR NOT COALESCE(p_abstained_candidate_ids, '{}') <@ current_job.candidate_ids THEN
        RAISE EXCEPTION 'adjudication_candidate_not_in_job';
    END IF;
    IF p_disposition = 'adjudicated_selected'
       AND cardinality(COALESCE(p_selected_candidate_ids, '{}')) = 0 THEN
        RAISE EXCEPTION 'selected_disposition_requires_candidate';
    END IF;
    IF p_disposition = 'adjudicated_rejected'
       AND cardinality(COALESCE(p_rejected_candidate_ids, '{}')) = 0 THEN
        RAISE EXCEPTION 'rejected_disposition_requires_candidate';
    END IF;
    IF p_disposition = 'abstained_insufficient_evidence'
       AND (NOT p_insufficient_evidence OR cardinality(COALESCE(p_abstained_candidate_ids, '{}')) = 0) THEN
        RAISE EXCEPTION 'abstention_requires_insufficient_evidence';
    END IF;

    INSERT INTO public.gold_star_adjudication_results (
        result_id, job_id, result_version, selected_candidate_ids,
        rejected_candidate_ids, abstained_candidate_ids, reason_codes,
        applicability_conditions, abstention_boundaries, evidence_refs,
        insufficient_evidence, adjudicator_provider, adjudicator_model, adjudicated_at
    ) VALUES (
        p_result_id, p_job_id, p_result_version,
        COALESCE(p_selected_candidate_ids, '{}'),
        COALESCE(p_rejected_candidate_ids, '{}'),
        COALESCE(p_abstained_candidate_ids, '{}'),
        COALESCE(p_reason_codes, '{}'::jsonb),
        COALESCE(p_applicability_conditions, '{}'),
        COALESCE(p_abstention_boundaries, '{}'),
        COALESCE(p_evidence_refs, '{}'),
        COALESCE(p_insufficient_evidence, FALSE),
        p_adjudicator_provider, p_adjudicator_model, clock_timestamp()
    );

    UPDATE public.gold_star_adjudication_jobs
       SET adjudication_state = p_disposition,
           claimed_at = NULL,
           lease_expires_at = NULL,
           worker_id = NULL,
           claim_token = NULL,
           claim_token_issued_at = NULL,
           completed_at = clock_timestamp(),
           updated_at = clock_timestamp(),
           last_error_class = NULL
     WHERE job_id = p_job_id;

    INSERT INTO public.gold_star_adjudication_events (
        event_id, job_id, previous_state, new_state, reason_code, worker_token, occurred_at
    ) VALUES (
        gen_random_uuid(), p_job_id, 'claimed', p_disposition,
        p_disposition, authenticated_worker_id, clock_timestamp()
    );
    RETURN TRUE;
END;
$complete$;

-- Normalize function ACLs while the migration executor still owns the routines.
-- REVOKE FROM PUBLIC alone is insufficient for a replaced legacy routine:
-- CREATE OR REPLACE preserves explicit grants to named roles. Remove every
-- pre-existing non-owner grantee before adding the intended admin/recovery ACLs.
DO $normalize_function_acls$
DECLARE
    routine RECORD;
    grantee RECORD;
BEGIN
    FOR routine IN
        SELECT procedure.oid,
               procedure.proname,
               pg_catalog.pg_get_function_identity_arguments(procedure.oid) AS identity_arguments,
               procedure.proowner,
               COALESCE(procedure.proacl, pg_catalog.acldefault('f', procedure.proowner)) AS acl
          FROM pg_catalog.pg_proc procedure
          JOIN pg_catalog.pg_namespace namespace ON namespace.oid = procedure.pronamespace
         WHERE namespace.nspname = 'public'
           AND procedure.proname IN (
               'gold_star_authenticated_worker_id',
               'gold_star_register_worker_principal',
               'gold_star_disable_worker_principal',
               'recover_expired_gold_star_adjudication_leases',
               'claim_gold_star_adjudication_jobs',
               'complete_gold_star_adjudication_job'
           )
    LOOP
        FOR grantee IN
            SELECT DISTINCT acl_entry.grantee, role_entry.rolname
              FROM pg_catalog.aclexplode(routine.acl) AS acl_entry
              JOIN pg_catalog.pg_roles AS role_entry ON role_entry.oid = acl_entry.grantee
             WHERE acl_entry.grantee <> routine.proowner
               AND acl_entry.grantee <> 0
        LOOP
            EXECUTE format(
                'REVOKE ALL PRIVILEGES ON FUNCTION public.%I(%s) FROM %I CASCADE',
                routine.proname, routine.identity_arguments, grantee.rolname
            );
        END LOOP;
        EXECUTE format(
            'REVOKE ALL PRIVILEGES ON FUNCTION public.%I(%s) FROM PUBLIC CASCADE',
            routine.proname, routine.identity_arguments
        );
    END LOOP;
END;
$normalize_function_acls$;

GRANT EXECUTE ON FUNCTION public.gold_star_register_worker_principal(NAME, UUID)
    TO gold_star_ledger_admin;
GRANT EXECUTE ON FUNCTION public.gold_star_disable_worker_principal(NAME)
    TO gold_star_ledger_admin;
GRANT EXECUTE ON FUNCTION public.recover_expired_gold_star_adjudication_leases()
    TO gold_star_ledger_recovery;

-- Transfer privileged routines only after their ACLs are complete.
ALTER FUNCTION public.gold_star_authenticated_worker_id() OWNER TO gold_star_ledger_owner;
ALTER FUNCTION public.gold_star_register_worker_principal(NAME, UUID) OWNER TO gold_star_ledger_owner;
ALTER FUNCTION public.gold_star_disable_worker_principal(NAME) OWNER TO gold_star_ledger_owner;
ALTER FUNCTION public.recover_expired_gold_star_adjudication_leases() OWNER TO gold_star_ledger_owner;
ALTER FUNCTION public.claim_gold_star_adjudication_jobs(INTEGER, INTEGER) OWNER TO gold_star_ledger_owner;
ALTER FUNCTION public.complete_gold_star_adjudication_job(
    UUID, BIGINT, UUID, UUID, TEXT, TEXT, TEXT[], TEXT[], TEXT[], JSONB,
    TEXT[], TEXT[], TEXT[], BOOLEAN, TEXT, TEXT
) OWNER TO gold_star_ledger_owner;

-- The function owner is intentionally distinct from the schema/table owner.
-- The function owner needs CREATE only transiently for ALTER FUNCTION OWNER.
REVOKE CREATE ON SCHEMA public FROM gold_star_ledger_owner;

-- Transfer all protected data objects and the schema itself to a dedicated
-- NOLOGIN schema owner. The migration executor has SET-only membership in this
-- role, so it can perform this transfer without inheriting schema-owner powers.
GRANT CREATE ON SCHEMA public TO gold_star_ledger_schema_owner;
ALTER TABLE public.gold_star_adjudication_jobs OWNER TO gold_star_ledger_schema_owner;
ALTER TABLE public.gold_star_adjudication_events OWNER TO gold_star_ledger_schema_owner;
ALTER TABLE public.gold_star_adjudication_results OWNER TO gold_star_ledger_schema_owner;
ALTER TABLE public.provider_capacity_reservations OWNER TO gold_star_ledger_schema_owner;
ALTER TABLE public.gold_star_worker_principals OWNER TO gold_star_ledger_schema_owner;
ALTER SCHEMA public OWNER TO gold_star_ledger_schema_owner;


-- DBA pre-provisioning contract:
--   * create all four constrained NOLOGIN roles before migration;
--   * grant migration_executor SET-only membership in gold_star_ledger_owner
--     and gold_star_ledger_schema_owner (ADMIN FALSE, INHERIT FALSE, SET TRUE);
--   * grant the approved provisioning login membership in gold_star_ledger_admin;
--   * grant the designated recovery login membership in gold_star_ledger_recovery;
--   * after successful migration, revoke both temporary executor memberships
--     and verify it owns neither the public schema nor protected ledger tables.
-- The migration deliberately does not create roles or manage login identities.

COMMIT;

