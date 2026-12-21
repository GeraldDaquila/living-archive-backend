-- Gold Star claim capability and lease-fenced completion, migration 0003.
-- Requires the operator-provisioned NOLOGIN role gold_star_worker.
-- This migration is additive; it does not enable production integration.
BEGIN;

DO $role_check$
BEGIN
    IF NOT EXISTS (
        SELECT 1 FROM pg_catalog.pg_roles
        WHERE rolname = 'gold_star_worker'
          AND NOT rolcanlogin AND NOT rolsuper AND NOT rolcreatedb
          AND NOT rolcreaterole AND NOT rolbypassrls AND NOT rolinherit
    ) THEN
        RAISE EXCEPTION 'required_role_missing_or_unsafe: gold_star_worker';
    END IF;
    IF NOT EXISTS (
        SELECT 1 FROM pg_catalog.pg_roles
        WHERE rolname = 'gold_star_ledger_owner'
          AND NOT rolcanlogin AND NOT rolsuper AND NOT rolcreatedb
          AND NOT rolcreaterole AND NOT rolbypassrls AND NOT rolinherit
    ) THEN
        RAISE EXCEPTION 'required_role_missing_or_unsafe: gold_star_ledger_owner';
    END IF;
    IF pg_catalog.has_schema_privilege('gold_star_worker', 'public', 'CREATE')
       OR pg_catalog.has_schema_privilege('gold_star_ledger_owner', 'public', 'CREATE') THEN
        RAISE EXCEPTION 'worker_and_ledger_owner_must_not_have_public_schema_create';
    END IF;
    IF NOT pg_catalog.pg_has_role(current_user, 'gold_star_ledger_owner', 'MEMBER') THEN
        RAISE EXCEPTION 'migration_principal_must_be_member_of_gold_star_ledger_owner';
    END IF;
END;
$role_check$;

CREATE EXTENSION IF NOT EXISTS pgcrypto WITH SCHEMA public;

DO $extension_schema$
BEGIN
    IF NOT EXISTS (
        SELECT 1
        FROM pg_catalog.pg_extension e
        JOIN pg_catalog.pg_namespace n ON n.oid = e.extnamespace
        WHERE e.extname = 'pgcrypto'
          AND n.nspname = 'public'
    ) THEN
        RAISE EXCEPTION 'pgcrypto_must_be_installed_in_public_schema';
    END IF;
END;
$extension_schema$;

DO $active_claims$
BEGIN
    IF EXISTS (
        SELECT 1 FROM public.gold_star_adjudication_jobs
        WHERE adjudication_state = 'claimed'
    ) THEN
        RAISE EXCEPTION 'active_claims_must_be_drained_before_migration_0003';
    END IF;
END;
$active_claims$;

ALTER TABLE public.gold_star_adjudication_jobs
    ADD COLUMN IF NOT EXISTS claim_token_hash BYTEA;

ALTER TABLE public.gold_star_adjudication_jobs
    DROP CONSTRAINT IF EXISTS gold_star_claim_token_hash_length;

ALTER TABLE public.gold_star_adjudication_jobs
    ADD CONSTRAINT gold_star_claim_token_hash_length
    CHECK (claim_token_hash IS NULL OR octet_length(claim_token_hash) = 32);

ALTER TABLE public.gold_star_adjudication_jobs
    DROP CONSTRAINT IF EXISTS gold_star_claim_token_state_consistency;

ALTER TABLE public.gold_star_adjudication_jobs
    ADD CONSTRAINT gold_star_claim_token_state_consistency
    CHECK (
        (adjudication_state = 'claimed') = (claim_token_hash IS NOT NULL)
    );

-- The legacy caller-supplied UUID protocol is disabled. Runtime access is
-- reintroduced only through the capability-based v2 functions below.
REVOKE ALL ON FUNCTION public.claim_gold_star_adjudication_jobs(UUID, INTEGER, INTEGER) FROM PUBLIC;
REVOKE ALL ON FUNCTION public.complete_gold_star_adjudication_job(
    UUID, UUID, UUID, TEXT, TEXT, TEXT[], TEXT[], TEXT[], JSONB,
    TEXT[], TEXT[], TEXT[], BOOLEAN, TEXT, TEXT
) FROM PUBLIC;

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
          AND lease_expires_at <= pg_catalog.clock_timestamp()
        ORDER BY lease_expires_at, job_id
        FOR UPDATE SKIP LOCKED
    ),
    reset AS (
        UPDATE public.gold_star_adjudication_jobs AS job
        SET adjudication_state = CASE
                WHEN job.attempt_count >= 3 THEN 'retry_exhausted'
                ELSE 'queued'
            END,
            available_at = CASE
                WHEN job.attempt_count >= 3 THEN job.available_at
                ELSE pg_catalog.clock_timestamp() + pg_catalog.make_interval(secs => 15 * job.attempt_count)
            END,
            claimed_at = NULL,
            lease_expires_at = NULL,
            worker_id = NULL,
            claim_token_hash = NULL,
            completed_at = CASE
                WHEN job.attempt_count >= 3 THEN pg_catalog.clock_timestamp()
                ELSE NULL
            END,
            updated_at = pg_catalog.clock_timestamp(),
            last_error_class = 'timeout'
        FROM expired
        WHERE job.job_id = expired.job_id
        RETURNING job.job_id, job.adjudication_state
    ),
    logged AS (
        INSERT INTO public.gold_star_adjudication_events (
            event_id, job_id, previous_state, new_state,
            reason_code, worker_token, occurred_at
        )
        SELECT pg_catalog.gen_random_uuid(), reset.job_id, 'claimed',
               reset.adjudication_state,
               CASE WHEN reset.adjudication_state = 'queued'
                    THEN 'lease_expired_requeued'
                    ELSE 'lease_expired_retry_exhausted'
               END,
               expired.worker_id, pg_catalog.clock_timestamp()
        FROM reset
        JOIN expired USING (job_id)
        RETURNING job_id
    )
    SELECT pg_catalog.count(*)::INTEGER INTO recovered_count FROM logged;
    RETURN recovered_count;
END;
$recover$;

CREATE OR REPLACE FUNCTION public.claim_gold_star_adjudication_jobs_v2(
    p_limit INTEGER DEFAULT 1,
    p_lease_seconds INTEGER DEFAULT 120
)
RETURNS TABLE (
    job_id UUID,
    request_id CHAR(32),
    candidate_ids TEXT[],
    delivered_answer_provenance TEXT,
    composition_state TEXT,
    attempt_count SMALLINT,
    lease_expires_at TIMESTAMPTZ,
    claim_token TEXT
)
LANGUAGE plpgsql
SECURITY DEFINER
SET search_path = pg_catalog
AS $claim$
BEGIN
    IF p_limit IS NULL OR p_limit < 1 OR p_limit > 8 THEN
        RAISE EXCEPTION 'claim_limit_out_of_range';
    END IF;
    IF p_lease_seconds IS NULL OR p_lease_seconds < 10 OR p_lease_seconds > 900 THEN
        RAISE EXCEPTION 'lease_seconds_out_of_range';
    END IF;

    PERFORM public.recover_expired_gold_star_adjudication_leases();

    RETURN QUERY
    WITH picked AS MATERIALIZED (
        SELECT j.job_id
        FROM public.gold_star_adjudication_jobs AS j
        WHERE j.adjudication_state = 'queued'
          AND j.available_at <= pg_catalog.clock_timestamp()
          AND j.attempt_count < 3
        ORDER BY j.available_at, j.created_at, j.job_id
        FOR UPDATE SKIP LOCKED
        LIMIT p_limit
    ),
    tokenized AS MATERIALIZED (
        SELECT p.job_id,
               pg_catalog.encode(public.gen_random_bytes(32), 'hex') AS raw_token
        FROM picked AS p
    ),
    claimed AS (
        UPDATE public.gold_star_adjudication_jobs AS j
        SET adjudication_state = 'claimed',
            attempt_count = j.attempt_count + 1,
            claimed_at = pg_catalog.clock_timestamp(),
            lease_expires_at = pg_catalog.clock_timestamp()
                + pg_catalog.make_interval(secs => p_lease_seconds),
            updated_at = pg_catalog.clock_timestamp(),
            worker_id = pg_catalog.gen_random_uuid(),
            claim_token_hash = public.digest(
                pg_catalog.convert_to(tokenized.raw_token, 'UTF8'), 'sha256'
            )
        FROM tokenized
        WHERE j.job_id = tokenized.job_id
        RETURNING j.job_id, j.request_id, j.candidate_ids,
                  j.delivered_answer_provenance, j.composition_state,
                  j.attempt_count, j.lease_expires_at, j.worker_id
    ),
    logged AS (
        INSERT INTO public.gold_star_adjudication_events (
            event_id, job_id, previous_state, new_state,
            reason_code, worker_token, occurred_at
        )
        SELECT pg_catalog.gen_random_uuid(), c.job_id, 'queued', 'claimed',
               'worker_claimed', c.worker_id, pg_catalog.clock_timestamp()
        FROM claimed AS c
        RETURNING gold_star_adjudication_events.job_id
    )
    SELECT c.job_id, c.request_id, c.candidate_ids,
           c.delivered_answer_provenance, c.composition_state,
           c.attempt_count, c.lease_expires_at, t.raw_token
    FROM claimed AS c
    JOIN tokenized AS t ON t.job_id = c.job_id
    JOIN logged AS l ON l.job_id = c.job_id;
END;
$claim$;

CREATE OR REPLACE FUNCTION public.complete_gold_star_adjudication_job_v2(
    p_job_id UUID,
    p_claim_token TEXT,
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
    supplied_hash BYTEA;
    completion_time TIMESTAMPTZ;
BEGIN
    IF p_claim_token IS NULL OR length(p_claim_token) <> 64
       OR p_claim_token !~ '^[0-9a-f]{64}$' THEN
        RAISE EXCEPTION 'job_lease_not_owned';
    END IF;
    supplied_hash := public.digest(pg_catalog.convert_to(p_claim_token, 'UTF8'), 'sha256');

    SELECT * INTO current_job
    FROM public.gold_star_adjudication_jobs
    WHERE job_id = p_job_id
    FOR UPDATE;

    completion_time := pg_catalog.clock_timestamp();
    IF NOT FOUND
       OR current_job.adjudication_state <> 'claimed'
       OR current_job.claim_token_hash IS DISTINCT FROM supplied_hash
       OR current_job.lease_expires_at IS NULL
       OR current_job.lease_expires_at <= completion_time THEN
        RAISE EXCEPTION 'job_lease_not_owned';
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
       AND pg_catalog.cardinality(COALESCE(p_selected_candidate_ids, '{}')) = 0 THEN
        RAISE EXCEPTION 'selected_disposition_requires_candidate';
    END IF;
    IF p_disposition = 'adjudicated_rejected'
       AND pg_catalog.cardinality(COALESCE(p_rejected_candidate_ids, '{}')) = 0 THEN
        RAISE EXCEPTION 'rejected_disposition_requires_candidate';
    END IF;
    IF p_disposition = 'abstained_insufficient_evidence'
       AND (
           NOT p_insufficient_evidence
           OR pg_catalog.cardinality(COALESCE(p_abstained_candidate_ids, '{}')) = 0
       ) THEN
        RAISE EXCEPTION 'abstention_requires_insufficient_evidence';
    END IF;

    -- Recheck at the write boundary as well as after row-lock acquisition.
    IF current_job.lease_expires_at <= pg_catalog.clock_timestamp() THEN
        RAISE EXCEPTION 'job_lease_not_owned';
    END IF;

    INSERT INTO public.gold_star_adjudication_results (
        result_id, job_id, result_version, selected_candidate_ids,
        rejected_candidate_ids, abstained_candidate_ids, reason_codes,
        applicability_conditions, abstention_boundaries, evidence_refs,
        insufficient_evidence, adjudicator_provider, adjudicator_model,
        adjudicated_at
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
        p_adjudicator_provider, p_adjudicator_model, completion_time
    );

    UPDATE public.gold_star_adjudication_jobs
    SET adjudication_state = p_disposition,
        claimed_at = NULL,
        lease_expires_at = NULL,
        worker_id = NULL,
        claim_token_hash = NULL,
        completed_at = completion_time,
        updated_at = completion_time,
        last_error_class = NULL
    WHERE job_id = p_job_id;

    INSERT INTO public.gold_star_adjudication_events (
        event_id, job_id, previous_state, new_state,
        reason_code, worker_token, occurred_at
    ) VALUES (
        pg_catalog.gen_random_uuid(), p_job_id, 'claimed', p_disposition,
        p_disposition, current_job.worker_id, completion_time
    );

    RETURN TRUE;
END;
$complete$;

-- SECURITY DEFINER routines run as a dedicated NOLOGIN, non-superuser owner.
-- Its table rights are limited to the queue and append-only result/event writes.
GRANT USAGE ON SCHEMA public TO gold_star_ledger_owner, gold_star_worker;
-- PostgreSQL requires the new function owner to have CREATE on the containing
-- schema during ALTER FUNCTION OWNER. Remove this temporary privilege directly
-- after ownership transfer.
GRANT CREATE ON SCHEMA public TO gold_star_ledger_owner;
GRANT SELECT ON TABLE public.gold_star_adjudication_jobs
    TO gold_star_ledger_owner;
GRANT UPDATE (
    adjudication_state, attempt_count, available_at, claimed_at,
    lease_expires_at, worker_id, claim_token_hash, completed_at,
    updated_at, last_error_class
) ON TABLE public.gold_star_adjudication_jobs
    TO gold_star_ledger_owner;
GRANT INSERT ON TABLE
    public.gold_star_adjudication_results,
    public.gold_star_adjudication_events
    TO gold_star_ledger_owner;
-- Data-modifying CTEs read the returned job_id from event inserts.
GRANT SELECT (job_id) ON TABLE public.gold_star_adjudication_events
    TO gold_star_ledger_owner;

ALTER FUNCTION public.recover_expired_gold_star_adjudication_leases()
    OWNER TO gold_star_ledger_owner;
ALTER FUNCTION public.claim_gold_star_adjudication_jobs_v2(INTEGER, INTEGER)
    OWNER TO gold_star_ledger_owner;
ALTER FUNCTION public.complete_gold_star_adjudication_job_v2(
    UUID, TEXT, UUID, TEXT, TEXT, TEXT[], TEXT[], TEXT[], JSONB,
    TEXT[], TEXT[], TEXT[], BOOLEAN, TEXT, TEXT
) OWNER TO gold_star_ledger_owner;

REVOKE CREATE ON SCHEMA public FROM gold_star_ledger_owner;

-- No runtime principal receives table access or the legacy caller-asserted API.
REVOKE ALL ON TABLE
    public.gold_star_adjudication_jobs,
    public.gold_star_adjudication_results,
    public.provider_capacity_reservations,
    public.gold_star_adjudication_events
FROM PUBLIC, gold_star_worker;

REVOKE ALL ON FUNCTION public.enqueue_gold_star_adjudication_job(
    UUID, CHAR(32), SMALLINT, CHAR(64), TEXT[], TEXT, TEXT
) FROM PUBLIC, gold_star_worker;
REVOKE ALL ON FUNCTION public.claim_gold_star_adjudication_jobs(UUID, INTEGER, INTEGER)
FROM PUBLIC, gold_star_worker;
REVOKE ALL ON FUNCTION public.complete_gold_star_adjudication_job(
    UUID, UUID, UUID, TEXT, TEXT, TEXT[], TEXT[], TEXT[], JSONB,
    TEXT[], TEXT[], TEXT[], BOOLEAN, TEXT, TEXT
) FROM PUBLIC, gold_star_worker;
REVOKE ALL ON FUNCTION public.reserve_provider_capacity(UUID, TEXT, INTEGER, INTEGER, INTEGER)
FROM PUBLIC, gold_star_worker;
REVOKE ALL ON FUNCTION public.finalize_provider_capacity_reservation(UUID, TEXT)
FROM PUBLIC, gold_star_worker;
REVOKE ALL ON FUNCTION public.recover_expired_gold_star_adjudication_leases()
FROM PUBLIC, gold_star_worker;

REVOKE ALL ON FUNCTION public.claim_gold_star_adjudication_jobs_v2(INTEGER, INTEGER)
FROM PUBLIC;
REVOKE ALL ON FUNCTION public.complete_gold_star_adjudication_job_v2(
    UUID, TEXT, UUID, TEXT, TEXT, TEXT[], TEXT[], TEXT[], JSONB,
    TEXT[], TEXT[], TEXT[], BOOLEAN, TEXT, TEXT
) FROM PUBLIC;

GRANT EXECUTE ON FUNCTION public.claim_gold_star_adjudication_jobs_v2(INTEGER, INTEGER)
TO gold_star_worker;
GRANT EXECUTE ON FUNCTION public.complete_gold_star_adjudication_job_v2(
    UUID, TEXT, UUID, TEXT, TEXT, TEXT[], TEXT[], TEXT[], JSONB,
    TEXT[], TEXT[], TEXT[], BOOLEAN, TEXT, TEXT
) TO gold_star_worker;

COMMIT;
