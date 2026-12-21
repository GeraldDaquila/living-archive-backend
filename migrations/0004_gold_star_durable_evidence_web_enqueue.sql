-- Gold Star durable evidence references and restricted web enqueue, migration 0004.
-- Requires operator-provisioned NOLOGIN roles:
--   gold_star_web_enqueue (runtime group; no direct table privileges)
--   gold_star_enqueue_owner (SECURITY DEFINER owner; no login/inherit)
-- Membership for the actual Render web database login is intentionally not granted here.
BEGIN;

DO $role_check$
BEGIN
    IF NOT EXISTS (
        SELECT 1 FROM pg_catalog.pg_roles
        WHERE rolname = 'gold_star_web_enqueue'
          AND NOT rolcanlogin AND NOT rolsuper AND NOT rolcreatedb
          AND NOT rolcreaterole AND NOT rolbypassrls AND NOT rolinherit
    ) THEN
        RAISE EXCEPTION 'required_role_missing_or_unsafe: gold_star_web_enqueue';
    END IF;
    IF NOT EXISTS (
        SELECT 1 FROM pg_catalog.pg_roles
        WHERE rolname = 'gold_star_enqueue_owner'
          AND NOT rolcanlogin AND NOT rolsuper AND NOT rolcreatedb
          AND NOT rolcreaterole AND NOT rolbypassrls AND NOT rolinherit
    ) THEN
        RAISE EXCEPTION 'required_role_missing_or_unsafe: gold_star_enqueue_owner';
    END IF;
    IF pg_catalog.has_schema_privilege('gold_star_web_enqueue', 'public', 'CREATE')
       OR pg_catalog.has_schema_privilege('gold_star_enqueue_owner', 'public', 'CREATE') THEN
        RAISE EXCEPTION 'enqueue_roles_must_not_have_public_schema_create';
    END IF;
    IF NOT pg_catalog.pg_has_role(current_user, 'gold_star_ledger_owner', 'MEMBER')
       OR NOT pg_catalog.pg_has_role(current_user, 'gold_star_enqueue_owner', 'MEMBER') THEN
        RAISE EXCEPTION 'migration_principal_must_be_member_of_ledger_and_enqueue_owners';
    END IF;
END;
$role_check$;

ALTER TABLE public.gold_star_adjudication_jobs
    ADD COLUMN IF NOT EXISTS evidence_reference_kind TEXT NOT NULL DEFAULT 'unavailable',
    ADD COLUMN IF NOT EXISTS deterministic_plan_id TEXT,
    ADD COLUMN IF NOT EXISTS deterministic_plan_version TEXT,
    ADD COLUMN IF NOT EXISTS deterministic_evidence_span_ids TEXT[] NOT NULL DEFAULT '{}',
    ADD COLUMN IF NOT EXISTS deterministic_contribution_retained TEXT NOT NULL DEFAULT 'not_applicable';

CREATE OR REPLACE FUNCTION public.gold_star_valid_deterministic_span_ids(
    p_plan_id TEXT,
    p_span_ids TEXT[]
)
RETURNS BOOLEAN
LANGUAGE plpgsql
IMMUTABLE
SET search_path = pg_catalog
AS $validate$
DECLARE
    span_id TEXT;
    seen TEXT[] := '{}';
BEGIN
    IF p_plan_id IS NULL OR p_plan_id !~ '^[a-z0-9_]+_v[1-9][0-9]*$'
       OR p_span_ids IS NULL
       OR pg_catalog.cardinality(p_span_ids) NOT BETWEEN 1 AND 16 THEN
        RETURN FALSE;
    END IF;
    FOREACH span_id IN ARRAY p_span_ids LOOP
        IF span_id IS NULL
           OR pg_catalog.left(span_id, pg_catalog.length(p_plan_id) + 6) <> (p_plan_id || '.span_')
           OR pg_catalog.substring(span_id FROM pg_catalog.length(p_plan_id) + 7)
                NOT IN ('01','02','03','04','05','06','07','08',
                        '09','10','11','12','13','14','15','16') THEN
            RETURN FALSE;
        END IF;
        IF span_id = ANY(seen) THEN
            RETURN FALSE;
        END IF;
        seen := pg_catalog.array_append(seen, span_id);
    END LOOP;
    RETURN TRUE;
END;
$validate$;

REVOKE ALL ON FUNCTION public.gold_star_valid_deterministic_span_ids(TEXT, TEXT[])
    FROM PUBLIC;
GRANT EXECUTE ON FUNCTION public.gold_star_valid_deterministic_span_ids(TEXT, TEXT[])
    TO gold_star_enqueue_owner, gold_star_ledger_owner;

ALTER TABLE public.gold_star_adjudication_jobs
    DROP CONSTRAINT IF EXISTS gold_star_evidence_reference_contract;
ALTER TABLE public.gold_star_adjudication_jobs
    ADD CONSTRAINT gold_star_evidence_reference_contract CHECK (
        evidence_reference_kind IN ('provider_delivered', 'deterministic_registered', 'unavailable')
        AND deterministic_contribution_retained IN ('retained', 'not_retained', 'not_verified', 'not_applicable')
        AND cardinality(deterministic_evidence_span_ids) <= 16
        AND (
            (
                evidence_reference_kind = 'deterministic_registered'
                AND deterministic_plan_id IS NOT NULL
                AND deterministic_plan_id ~ '^[a-z0-9]+(_[a-z0-9]+)*_v[1-9][0-9]*$'
                AND deterministic_plan_version IS NOT NULL
                AND deterministic_plan_version ~ '^[1-9][0-9]*$'
                AND deterministic_plan_id ~ ('_v' || deterministic_plan_version || '$')
                AND cardinality(deterministic_evidence_span_ids) BETWEEN 1 AND 16
                AND public.gold_star_valid_deterministic_span_ids(
                    deterministic_plan_id, deterministic_evidence_span_ids
                )
                AND deterministic_contribution_retained IN ('retained', 'not_retained', 'not_verified')
            )
            OR
            (
                evidence_reference_kind IN ('provider_delivered', 'unavailable')
                AND deterministic_plan_id IS NULL
                AND deterministic_plan_version IS NULL
                AND cardinality(deterministic_evidence_span_ids) = 0
                AND deterministic_contribution_retained = 'not_applicable'
            )
        )
    );

-- Existing rows without reconstructable references are terminally ineligible;
-- do not let the worker spend provider capacity on evidence that cannot be rebuilt.
WITH ineligible AS (
    UPDATE public.gold_star_adjudication_jobs
    SET adjudication_state = 'not_eligible',
        completed_at = pg_catalog.clock_timestamp(),
        updated_at = pg_catalog.clock_timestamp()
    WHERE evidence_reference_kind = 'unavailable'
      AND adjudication_state = 'queued'
    RETURNING job_id
)
INSERT INTO public.gold_star_adjudication_events (
    event_id, job_id, previous_state, new_state, reason_code, occurred_at
)
SELECT pg_catalog.gen_random_uuid(), job_id, 'queued', 'not_eligible',
       'durable_evidence_unavailable', pg_catalog.clock_timestamp()
FROM ineligible;

-- Replace the v2 claim signature so workers receive the exact persisted evidence package.
DROP FUNCTION public.claim_gold_star_adjudication_jobs_v2(INTEGER, INTEGER);
CREATE FUNCTION public.claim_gold_star_adjudication_jobs_v2(
    p_limit INTEGER DEFAULT 1,
    p_lease_seconds INTEGER DEFAULT 120
)
RETURNS TABLE (
    job_id UUID,
    request_id CHAR(32),
    candidate_ids TEXT[],
    delivered_answer_provenance TEXT,
    composition_state TEXT,
    evidence_reference_kind TEXT,
    deterministic_plan_id TEXT,
    deterministic_plan_version TEXT,
    deterministic_evidence_span_ids TEXT[],
    deterministic_contribution_retained TEXT,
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
          AND j.evidence_reference_kind <> 'unavailable'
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
                  j.evidence_reference_kind, j.deterministic_plan_id,
                  j.deterministic_plan_version, j.deterministic_evidence_span_ids,
                  j.deterministic_contribution_retained,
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
           c.evidence_reference_kind, c.deterministic_plan_id,
           c.deterministic_plan_version, c.deterministic_evidence_span_ids,
           c.deterministic_contribution_retained,
           c.attempt_count, c.lease_expires_at, t.raw_token
    FROM claimed AS c
    JOIN tokenized AS t ON t.job_id = c.job_id
    JOIN logged AS l ON l.job_id = c.job_id;
END;
$claim$;

-- DROP/CREATE resets ownership and ACLs; restore the restricted definer owner explicitly.
GRANT CREATE ON SCHEMA public TO gold_star_ledger_owner;
ALTER FUNCTION public.claim_gold_star_adjudication_jobs_v2(INTEGER, INTEGER)
    OWNER TO gold_star_ledger_owner;
REVOKE CREATE ON SCHEMA public FROM gold_star_ledger_owner;
REVOKE ALL ON FUNCTION public.claim_gold_star_adjudication_jobs_v2(INTEGER, INTEGER)
    FROM PUBLIC;
GRANT EXECUTE ON FUNCTION public.claim_gold_star_adjudication_jobs_v2(INTEGER, INTEGER)
    TO gold_star_worker;

GRANT USAGE ON SCHEMA public TO gold_star_enqueue_owner, gold_star_web_enqueue;
GRANT CREATE ON SCHEMA public TO gold_star_enqueue_owner;
GRANT INSERT (
    job_id, request_id, attempt_ordinal, candidate_set_fingerprint,
    candidate_ids, delivered_answer_provenance, composition_state,
    evidence_reference_kind, deterministic_plan_id, deterministic_plan_version,
    deterministic_evidence_span_ids, deterministic_contribution_retained,
    adjudication_state
) ON TABLE public.gold_star_adjudication_jobs TO gold_star_enqueue_owner;
GRANT SELECT (
    job_id, request_id, attempt_ordinal, candidate_set_fingerprint,
    candidate_ids, delivered_answer_provenance, composition_state, adjudication_kind,
    evidence_reference_kind, deterministic_plan_id, deterministic_plan_version,
    deterministic_evidence_span_ids, deterministic_contribution_retained
) ON TABLE public.gold_star_adjudication_jobs TO gold_star_enqueue_owner;
GRANT INSERT (
    event_id, job_id, previous_state, new_state, reason_code, occurred_at
) ON TABLE public.gold_star_adjudication_events TO gold_star_enqueue_owner;
GRANT SELECT (job_id) ON TABLE public.gold_star_adjudication_events
    TO gold_star_enqueue_owner;

CREATE OR REPLACE FUNCTION public.enqueue_gold_star_adjudication_job_v2(
    p_job_id UUID,
    p_request_id CHAR(32),
    p_attempt_ordinal SMALLINT,
    p_candidate_set_fingerprint CHAR(64),
    p_candidate_ids TEXT[],
    p_delivered_answer_provenance TEXT,
    p_composition_state TEXT,
    p_evidence_reference_kind TEXT,
    p_deterministic_plan_id TEXT DEFAULT NULL,
    p_deterministic_plan_version TEXT DEFAULT NULL,
    p_deterministic_evidence_span_ids TEXT[] DEFAULT '{}',
    p_deterministic_contribution_retained TEXT DEFAULT 'not_applicable'
)
RETURNS UUID
LANGUAGE plpgsql
SECURITY DEFINER
SET search_path = pg_catalog
AS $enqueue$
DECLARE
    stored_job_id UUID;
    stored_fingerprint CHAR(64);
    stored_candidate_ids TEXT[];
    stored_provenance TEXT;
    stored_composition_state TEXT;
    stored_evidence_kind TEXT;
    stored_plan_id TEXT;
    stored_plan_version TEXT;
    stored_span_ids TEXT[];
    stored_retention TEXT;
BEGIN
    IF p_job_id IS NULL THEN
        RAISE EXCEPTION 'job_id_required';
    END IF;
    IF p_evidence_reference_kind IS NULL OR p_evidence_reference_kind NOT IN (
        'provider_delivered', 'deterministic_registered'
    ) THEN
        RAISE EXCEPTION 'evidence_reference_not_enqueue_eligible';
    END IF;
    IF p_evidence_reference_kind = 'deterministic_registered'
       AND p_deterministic_contribution_retained <> 'retained' THEN
        RAISE EXCEPTION 'deterministic_evidence_not_retained';
    END IF;

    INSERT INTO public.gold_star_adjudication_jobs (
        job_id, request_id, attempt_ordinal, candidate_set_fingerprint,
        candidate_ids, delivered_answer_provenance, composition_state,
        evidence_reference_kind, deterministic_plan_id, deterministic_plan_version,
        deterministic_evidence_span_ids, deterministic_contribution_retained,
        adjudication_state
    ) VALUES (
        p_job_id, p_request_id, p_attempt_ordinal, p_candidate_set_fingerprint,
        p_candidate_ids, p_delivered_answer_provenance, p_composition_state,
        p_evidence_reference_kind, p_deterministic_plan_id, p_deterministic_plan_version,
        COALESCE(p_deterministic_evidence_span_ids, '{}'),
        p_deterministic_contribution_retained, 'queued'
    )
    ON CONFLICT (request_id, attempt_ordinal, adjudication_kind) DO NOTHING
    RETURNING job_id INTO stored_job_id;

    IF FOUND THEN
        INSERT INTO public.gold_star_adjudication_events (
            event_id, job_id, previous_state, new_state, reason_code, occurred_at
        ) VALUES (
            pg_catalog.gen_random_uuid(), stored_job_id, NULL, 'queued',
            'job_enqueued', pg_catalog.clock_timestamp()
        );
        RETURN stored_job_id;
    END IF;

    SELECT job_id, candidate_set_fingerprint, candidate_ids,
           delivered_answer_provenance, composition_state,
           evidence_reference_kind, deterministic_plan_id,
           deterministic_plan_version, deterministic_evidence_span_ids,
           deterministic_contribution_retained
    INTO stored_job_id, stored_fingerprint, stored_candidate_ids,
         stored_provenance, stored_composition_state, stored_evidence_kind,
         stored_plan_id, stored_plan_version, stored_span_ids, stored_retention
    FROM public.gold_star_adjudication_jobs
    WHERE request_id = p_request_id
      AND attempt_ordinal = p_attempt_ordinal
      AND adjudication_kind = 'gold_star_candidate';

    IF stored_fingerprint IS DISTINCT FROM p_candidate_set_fingerprint
       OR stored_candidate_ids IS DISTINCT FROM p_candidate_ids
       OR stored_provenance IS DISTINCT FROM p_delivered_answer_provenance
       OR stored_composition_state IS DISTINCT FROM p_composition_state
       OR stored_evidence_kind IS DISTINCT FROM p_evidence_reference_kind
       OR stored_plan_id IS DISTINCT FROM p_deterministic_plan_id
       OR stored_plan_version IS DISTINCT FROM p_deterministic_plan_version
       OR stored_span_ids IS DISTINCT FROM COALESCE(p_deterministic_evidence_span_ids, '{}')
       OR stored_retention IS DISTINCT FROM p_deterministic_contribution_retained THEN
        RAISE EXCEPTION 'idempotency_key_payload_conflict';
    END IF;
    RETURN stored_job_id;
END;
$enqueue$;

ALTER FUNCTION public.enqueue_gold_star_adjudication_job_v2(
    UUID, CHAR(32), SMALLINT, CHAR(64), TEXT[], TEXT, TEXT,
    TEXT, TEXT, TEXT, TEXT[], TEXT
) OWNER TO gold_star_enqueue_owner;
REVOKE CREATE ON SCHEMA public FROM gold_star_enqueue_owner;

REVOKE ALL ON FUNCTION public.enqueue_gold_star_adjudication_job_v2(
    UUID, CHAR(32), SMALLINT, CHAR(64), TEXT[], TEXT, TEXT,
    TEXT, TEXT, TEXT, TEXT[], TEXT
) FROM PUBLIC, gold_star_worker;
GRANT EXECUTE ON FUNCTION public.enqueue_gold_star_adjudication_job_v2(
    UUID, CHAR(32), SMALLINT, CHAR(64), TEXT[], TEXT, TEXT,
    TEXT, TEXT, TEXT, TEXT[], TEXT
) TO gold_star_web_enqueue;

-- Worker remains claim/complete only. No web principal gets table access.
REVOKE ALL ON TABLE public.gold_star_adjudication_jobs,
    public.gold_star_adjudication_results,
    public.provider_capacity_reservations,
    public.gold_star_adjudication_events
FROM gold_star_web_enqueue, gold_star_worker;

COMMIT;

           OR span_id = ANY(seen) THEN
            RETURN FALSE;
        END IF;
        seen := pg_catalog.array_append(seen, span_id);
    END LOOP;
    RETURN TRUE;
END;
$validate$;

ALTER TABLE public.gold_star_adjudication_jobs
    DROP CONSTRAINT IF EXISTS gold_star_evidence_reference_contract;
ALTER TABLE public.gold_star_adjudication_jobs
    ADD CONSTRAINT gold_star_evidence_reference_contract CHECK (
        evidence_reference_kind IN ('provider_delivered', 'deterministic_registered', 'unavailable')
        AND deterministic_contribution_retained IN ('retained', 'not_retained', 'not_verified', 'not_applicable')
        AND cardinality(deterministic_evidence_span_ids) <= 16
        AND (
            (
                evidence_reference_kind = 'deterministic_registered'
                AND deterministic_plan_id IS NOT NULL
                AND deterministic_plan_id ~ '^[a-z0-9]+(_[a-z0-9]+)*_v[1-9][0-9]*$'
                AND deterministic_plan_version IS NOT NULL
                AND deterministic_plan_version ~ '^[1-9][0-9]*$'
                AND deterministic_plan_id ~ ('_v' || deterministic_plan_version || '$')
                AND cardinality(deterministic_evidence_span_ids) BETWEEN 1 AND 16
                AND public.gold_star_valid_deterministic_span_ids(
                    deterministic_plan_id, deterministic_evidence_span_ids
                )
                AND deterministic_contribution_retained IN ('retained', 'not_retained', 'not_verified')
            )
            OR
            (
                evidence_reference_kind IN ('provider_delivered', 'unavailable')
                AND deterministic_plan_id IS NULL
                AND deterministic_plan_version IS NULL
                AND cardinality(deterministic_evidence_span_ids) = 0
                AND deterministic_contribution_retained = 'not_applicable'
            )
        )
    );

-- Existing rows without reconstructable references are terminally ineligible;
-- do not let the worker spend provider capacity on evidence that cannot be rebuilt.
WITH ineligible AS (
    UPDATE public.gold_star_adjudication_jobs
    SET adjudication_state = 'not_eligible',
        completed_at = pg_catalog.clock_timestamp(),
        updated_at = pg_catalog.clock_timestamp()
    WHERE evidence_reference_kind = 'unavailable'
      AND adjudication_state = 'queued'
    RETURNING job_id
)
INSERT INTO public.gold_star_adjudication_events (
    event_id, job_id, previous_state, new_state, reason_code, occurred_at
)
SELECT pg_catalog.gen_random_uuid(), job_id, 'queued', 'not_eligible',
       'durable_evidence_unavailable', pg_catalog.clock_timestamp()
FROM ineligible;

-- Replace the v2 claim signature so workers receive the exact persisted evidence package.
DROP FUNCTION public.claim_gold_star_adjudication_jobs_v2(INTEGER, INTEGER);
CREATE FUNCTION public.claim_gold_star_adjudication_jobs_v2(
    p_limit INTEGER DEFAULT 1,
    p_lease_seconds INTEGER DEFAULT 120
)
RETURNS TABLE (
    job_id UUID,
    request_id CHAR(32),
    candidate_ids TEXT[],
    delivered_answer_provenance TEXT,
    composition_state TEXT,
    evidence_reference_kind TEXT,
    deterministic_plan_id TEXT,
    deterministic_plan_version TEXT,
    deterministic_evidence_span_ids TEXT[],
    deterministic_contribution_retained TEXT,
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
          AND j.evidence_reference_kind <> 'unavailable'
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
                  j.evidence_reference_kind, j.deterministic_plan_id,
                  j.deterministic_plan_version, j.deterministic_evidence_span_ids,
                  j.deterministic_contribution_retained,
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
           c.evidence_reference_kind, c.deterministic_plan_id,
           c.deterministic_plan_version, c.deterministic_evidence_span_ids,
           c.deterministic_contribution_retained,
           c.attempt_count, c.lease_expires_at, t.raw_token
    FROM claimed AS c
    JOIN tokenized AS t ON t.job_id = c.job_id
    JOIN logged AS l ON l.job_id = c.job_id;
END;
$claim$;

-- DROP/CREATE resets ownership and ACLs; restore the restricted definer owner explicitly.
GRANT CREATE ON SCHEMA public TO gold_star_ledger_owner;
ALTER FUNCTION public.claim_gold_star_adjudication_jobs_v2(INTEGER, INTEGER)
    OWNER TO gold_star_ledger_owner;
REVOKE CREATE ON SCHEMA public FROM gold_star_ledger_owner;
REVOKE ALL ON FUNCTION public.claim_gold_star_adjudication_jobs_v2(INTEGER, INTEGER)
    FROM PUBLIC;
GRANT EXECUTE ON FUNCTION public.claim_gold_star_adjudication_jobs_v2(INTEGER, INTEGER)
    TO gold_star_worker;

GRANT USAGE ON SCHEMA public TO gold_star_enqueue_owner, gold_star_web_enqueue;
GRANT CREATE ON SCHEMA public TO gold_star_enqueue_owner;
GRANT INSERT (
    job_id, request_id, attempt_ordinal, candidate_set_fingerprint,
    candidate_ids, delivered_answer_provenance, composition_state,
    evidence_reference_kind, deterministic_plan_id, deterministic_plan_version,
    deterministic_evidence_span_ids, deterministic_contribution_retained,
    adjudication_state
) ON TABLE public.gold_star_adjudication_jobs TO gold_star_enqueue_owner;
GRANT SELECT (
    job_id, request_id, attempt_ordinal, candidate_set_fingerprint,
    candidate_ids, delivered_answer_provenance, composition_state, adjudication_kind,
    evidence_reference_kind, deterministic_plan_id, deterministic_plan_version,
    deterministic_evidence_span_ids, deterministic_contribution_retained
) ON TABLE public.gold_star_adjudication_jobs TO gold_star_enqueue_owner;
GRANT INSERT (
    event_id, job_id, previous_state, new_state, reason_code, occurred_at
) ON TABLE public.gold_star_adjudication_events TO gold_star_enqueue_owner;
GRANT SELECT (job_id) ON TABLE public.gold_star_adjudication_events
    TO gold_star_enqueue_owner;

CREATE OR REPLACE FUNCTION public.enqueue_gold_star_adjudication_job_v2(
    p_job_id UUID,
    p_request_id CHAR(32),
    p_attempt_ordinal SMALLINT,
    p_candidate_set_fingerprint CHAR(64),
    p_candidate_ids TEXT[],
    p_delivered_answer_provenance TEXT,
    p_composition_state TEXT,
    p_evidence_reference_kind TEXT,
    p_deterministic_plan_id TEXT DEFAULT NULL,
    p_deterministic_plan_version TEXT DEFAULT NULL,
    p_deterministic_evidence_span_ids TEXT[] DEFAULT '{}',
    p_deterministic_contribution_retained TEXT DEFAULT 'not_applicable'
)
RETURNS UUID
LANGUAGE plpgsql
SECURITY DEFINER
SET search_path = pg_catalog
AS $enqueue$
DECLARE
    stored_job_id UUID;
    stored_fingerprint CHAR(64);
    stored_candidate_ids TEXT[];
    stored_provenance TEXT;
    stored_composition_state TEXT;
    stored_evidence_kind TEXT;
    stored_plan_id TEXT;
    stored_plan_version TEXT;
    stored_span_ids TEXT[];
    stored_retention TEXT;
BEGIN
    IF p_job_id IS NULL THEN
        RAISE EXCEPTION 'job_id_required';
    END IF;
    IF p_evidence_reference_kind IS NULL OR p_evidence_reference_kind NOT IN (
        'provider_delivered', 'deterministic_registered'
    ) THEN
        RAISE EXCEPTION 'evidence_reference_not_enqueue_eligible';
    END IF;
    IF p_evidence_reference_kind = 'deterministic_registered'
       AND p_deterministic_contribution_retained <> 'retained' THEN
        RAISE EXCEPTION 'deterministic_evidence_not_retained';
    END IF;

    INSERT INTO public.gold_star_adjudication_jobs (
        job_id, request_id, attempt_ordinal, candidate_set_fingerprint,
        candidate_ids, delivered_answer_provenance, composition_state,
        evidence_reference_kind, deterministic_plan_id, deterministic_plan_version,
        deterministic_evidence_span_ids, deterministic_contribution_retained,
        adjudication_state
    ) VALUES (
        p_job_id, p_request_id, p_attempt_ordinal, p_candidate_set_fingerprint,
        p_candidate_ids, p_delivered_answer_provenance, p_composition_state,
        p_evidence_reference_kind, p_deterministic_plan_id, p_deterministic_plan_version,
        COALESCE(p_deterministic_evidence_span_ids, '{}'),
        p_deterministic_contribution_retained, 'queued'
    )
    ON CONFLICT (request_id, attempt_ordinal, adjudication_kind) DO NOTHING
    RETURNING job_id INTO stored_job_id;

    IF FOUND THEN
        INSERT INTO public.gold_star_adjudication_events (
            event_id, job_id, previous_state, new_state, reason_code, occurred_at
        ) VALUES (
            pg_catalog.gen_random_uuid(), stored_job_id, NULL, 'queued',
            'job_enqueued', pg_catalog.clock_timestamp()
        );
        RETURN stored_job_id;
    END IF;

    SELECT job_id, candidate_set_fingerprint, candidate_ids,
           delivered_answer_provenance, composition_state,
           evidence_reference_kind, deterministic_plan_id,
           deterministic_plan_version, deterministic_evidence_span_ids,
           deterministic_contribution_retained
    INTO stored_job_id, stored_fingerprint, stored_candidate_ids,
         stored_provenance, stored_composition_state, stored_evidence_kind,
         stored_plan_id, stored_plan_version, stored_span_ids, stored_retention
    FROM public.gold_star_adjudication_jobs
    WHERE request_id = p_request_id
      AND attempt_ordinal = p_attempt_ordinal
      AND adjudication_kind = 'gold_star_candidate';

    IF stored_fingerprint IS DISTINCT FROM p_candidate_set_fingerprint
       OR stored_candidate_ids IS DISTINCT FROM p_candidate_ids
       OR stored_provenance IS DISTINCT FROM p_delivered_answer_provenance
       OR stored_composition_state IS DISTINCT FROM p_composition_state
       OR stored_evidence_kind IS DISTINCT FROM p_evidence_reference_kind
       OR stored_plan_id IS DISTINCT FROM p_deterministic_plan_id
       OR stored_plan_version IS DISTINCT FROM p_deterministic_plan_version
       OR stored_span_ids IS DISTINCT FROM COALESCE(p_deterministic_evidence_span_ids, '{}')
       OR stored_retention IS DISTINCT FROM p_deterministic_contribution_retained THEN
        RAISE EXCEPTION 'idempotency_key_payload_conflict';
    END IF;
    RETURN stored_job_id;
END;
$enqueue$;

ALTER FUNCTION public.enqueue_gold_star_adjudication_job_v2(
    UUID, CHAR(32), SMALLINT, CHAR(64), TEXT[], TEXT, TEXT,
    TEXT, TEXT, TEXT, TEXT[], TEXT
) OWNER TO gold_star_enqueue_owner;
REVOKE CREATE ON SCHEMA public FROM gold_star_enqueue_owner;

REVOKE ALL ON FUNCTION public.enqueue_gold_star_adjudication_job_v2(
    UUID, CHAR(32), SMALLINT, CHAR(64), TEXT[], TEXT, TEXT,
    TEXT, TEXT, TEXT, TEXT[], TEXT
) FROM PUBLIC, gold_star_worker;
GRANT EXECUTE ON FUNCTION public.enqueue_gold_star_adjudication_job_v2(
    UUID, CHAR(32), SMALLINT, CHAR(64), TEXT[], TEXT, TEXT,
    TEXT, TEXT, TEXT, TEXT[], TEXT
) TO gold_star_web_enqueue;

-- Worker remains claim/complete only. No web principal gets table access.
REVOKE ALL ON TABLE public.gold_star_adjudication_jobs,
    public.gold_star_adjudication_results,
    public.provider_capacity_reservations,
    public.gold_star_adjudication_events
FROM gold_star_web_enqueue, gold_star_worker;

COMMIT;
 THEN
            RETURN FALSE;
        END IF;
        seen := pg_catalog.array_append(seen, span_id);
    END LOOP;
    RETURN TRUE;
END;
$validate$;

ALTER TABLE public.gold_star_adjudication_jobs
    DROP CONSTRAINT IF EXISTS gold_star_evidence_reference_contract;
ALTER TABLE public.gold_star_adjudication_jobs
    ADD CONSTRAINT gold_star_evidence_reference_contract CHECK (
        evidence_reference_kind IN ('provider_delivered', 'deterministic_registered', 'unavailable')
        AND deterministic_contribution_retained IN ('retained', 'not_retained', 'not_verified', 'not_applicable')
        AND cardinality(deterministic_evidence_span_ids) <= 16
        AND (
            (
                evidence_reference_kind = 'deterministic_registered'
                AND deterministic_plan_id IS NOT NULL
                AND deterministic_plan_id ~ '^[a-z0-9]+(_[a-z0-9]+)*_v[1-9][0-9]*$'
                AND deterministic_plan_version IS NOT NULL
                AND deterministic_plan_version ~ '^[1-9][0-9]*$'
                AND deterministic_plan_id ~ ('_v' || deterministic_plan_version || '$')
                AND cardinality(deterministic_evidence_span_ids) BETWEEN 1 AND 16
                AND public.gold_star_valid_deterministic_span_ids(
                    deterministic_plan_id, deterministic_evidence_span_ids
                )
                AND deterministic_contribution_retained IN ('retained', 'not_retained', 'not_verified')
            )
            OR
            (
                evidence_reference_kind IN ('provider_delivered', 'unavailable')
                AND deterministic_plan_id IS NULL
                AND deterministic_plan_version IS NULL
                AND cardinality(deterministic_evidence_span_ids) = 0
                AND deterministic_contribution_retained = 'not_applicable'
            )
        )
    );

-- Existing rows without reconstructable references are terminally ineligible;
-- do not let the worker spend provider capacity on evidence that cannot be rebuilt.
WITH ineligible AS (
    UPDATE public.gold_star_adjudication_jobs
    SET adjudication_state = 'not_eligible',
        completed_at = pg_catalog.clock_timestamp(),
        updated_at = pg_catalog.clock_timestamp()
    WHERE evidence_reference_kind = 'unavailable'
      AND adjudication_state = 'queued'
    RETURNING job_id
)
INSERT INTO public.gold_star_adjudication_events (
    event_id, job_id, previous_state, new_state, reason_code, occurred_at
)
SELECT pg_catalog.gen_random_uuid(), job_id, 'queued', 'not_eligible',
       'durable_evidence_unavailable', pg_catalog.clock_timestamp()
FROM ineligible;

-- Replace the v2 claim signature so workers receive the exact persisted evidence package.
DROP FUNCTION public.claim_gold_star_adjudication_jobs_v2(INTEGER, INTEGER);
CREATE FUNCTION public.claim_gold_star_adjudication_jobs_v2(
    p_limit INTEGER DEFAULT 1,
    p_lease_seconds INTEGER DEFAULT 120
)
RETURNS TABLE (
    job_id UUID,
    request_id CHAR(32),
    candidate_ids TEXT[],
    delivered_answer_provenance TEXT,
    composition_state TEXT,
    evidence_reference_kind TEXT,
    deterministic_plan_id TEXT,
    deterministic_plan_version TEXT,
    deterministic_evidence_span_ids TEXT[],
    deterministic_contribution_retained TEXT,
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
          AND j.evidence_reference_kind <> 'unavailable'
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
                  j.evidence_reference_kind, j.deterministic_plan_id,
                  j.deterministic_plan_version, j.deterministic_evidence_span_ids,
                  j.deterministic_contribution_retained,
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
           c.evidence_reference_kind, c.deterministic_plan_id,
           c.deterministic_plan_version, c.deterministic_evidence_span_ids,
           c.deterministic_contribution_retained,
           c.attempt_count, c.lease_expires_at, t.raw_token
    FROM claimed AS c
    JOIN tokenized AS t ON t.job_id = c.job_id
    JOIN logged AS l ON l.job_id = c.job_id;
END;
$claim$;

-- DROP/CREATE resets ownership and ACLs; restore the restricted definer owner explicitly.
GRANT CREATE ON SCHEMA public TO gold_star_ledger_owner;
ALTER FUNCTION public.claim_gold_star_adjudication_jobs_v2(INTEGER, INTEGER)
    OWNER TO gold_star_ledger_owner;
REVOKE CREATE ON SCHEMA public FROM gold_star_ledger_owner;
REVOKE ALL ON FUNCTION public.claim_gold_star_adjudication_jobs_v2(INTEGER, INTEGER)
    FROM PUBLIC;
GRANT EXECUTE ON FUNCTION public.claim_gold_star_adjudication_jobs_v2(INTEGER, INTEGER)
    TO gold_star_worker;

GRANT USAGE ON SCHEMA public TO gold_star_enqueue_owner, gold_star_web_enqueue;
GRANT CREATE ON SCHEMA public TO gold_star_enqueue_owner;
GRANT INSERT (
    job_id, request_id, attempt_ordinal, candidate_set_fingerprint,
    candidate_ids, delivered_answer_provenance, composition_state,
    evidence_reference_kind, deterministic_plan_id, deterministic_plan_version,
    deterministic_evidence_span_ids, deterministic_contribution_retained,
    adjudication_state
) ON TABLE public.gold_star_adjudication_jobs TO gold_star_enqueue_owner;
GRANT SELECT (
    job_id, request_id, attempt_ordinal, candidate_set_fingerprint,
    candidate_ids, delivered_answer_provenance, composition_state, adjudication_kind,
    evidence_reference_kind, deterministic_plan_id, deterministic_plan_version,
    deterministic_evidence_span_ids, deterministic_contribution_retained
) ON TABLE public.gold_star_adjudication_jobs TO gold_star_enqueue_owner;
GRANT INSERT (
    event_id, job_id, previous_state, new_state, reason_code, occurred_at
) ON TABLE public.gold_star_adjudication_events TO gold_star_enqueue_owner;
GRANT SELECT (job_id) ON TABLE public.gold_star_adjudication_events
    TO gold_star_enqueue_owner;

CREATE OR REPLACE FUNCTION public.enqueue_gold_star_adjudication_job_v2(
    p_job_id UUID,
    p_request_id CHAR(32),
    p_attempt_ordinal SMALLINT,
    p_candidate_set_fingerprint CHAR(64),
    p_candidate_ids TEXT[],
    p_delivered_answer_provenance TEXT,
    p_composition_state TEXT,
    p_evidence_reference_kind TEXT,
    p_deterministic_plan_id TEXT DEFAULT NULL,
    p_deterministic_plan_version TEXT DEFAULT NULL,
    p_deterministic_evidence_span_ids TEXT[] DEFAULT '{}',
    p_deterministic_contribution_retained TEXT DEFAULT 'not_applicable'
)
RETURNS UUID
LANGUAGE plpgsql
SECURITY DEFINER
SET search_path = pg_catalog
AS $enqueue$
DECLARE
    stored_job_id UUID;
    stored_fingerprint CHAR(64);
    stored_candidate_ids TEXT[];
    stored_provenance TEXT;
    stored_composition_state TEXT;
    stored_evidence_kind TEXT;
    stored_plan_id TEXT;
    stored_plan_version TEXT;
    stored_span_ids TEXT[];
    stored_retention TEXT;
BEGIN
    IF p_job_id IS NULL THEN
        RAISE EXCEPTION 'job_id_required';
    END IF;
    IF p_evidence_reference_kind IS NULL OR p_evidence_reference_kind NOT IN (
        'provider_delivered', 'deterministic_registered'
    ) THEN
        RAISE EXCEPTION 'evidence_reference_not_enqueue_eligible';
    END IF;
    IF p_evidence_reference_kind = 'deterministic_registered'
       AND p_deterministic_contribution_retained <> 'retained' THEN
        RAISE EXCEPTION 'deterministic_evidence_not_retained';
    END IF;

    INSERT INTO public.gold_star_adjudication_jobs (
        job_id, request_id, attempt_ordinal, candidate_set_fingerprint,
        candidate_ids, delivered_answer_provenance, composition_state,
        evidence_reference_kind, deterministic_plan_id, deterministic_plan_version,
        deterministic_evidence_span_ids, deterministic_contribution_retained,
        adjudication_state
    ) VALUES (
        p_job_id, p_request_id, p_attempt_ordinal, p_candidate_set_fingerprint,
        p_candidate_ids, p_delivered_answer_provenance, p_composition_state,
        p_evidence_reference_kind, p_deterministic_plan_id, p_deterministic_plan_version,
        COALESCE(p_deterministic_evidence_span_ids, '{}'),
        p_deterministic_contribution_retained, 'queued'
    )
    ON CONFLICT (request_id, attempt_ordinal, adjudication_kind) DO NOTHING
    RETURNING job_id INTO stored_job_id;

    IF FOUND THEN
        INSERT INTO public.gold_star_adjudication_events (
            event_id, job_id, previous_state, new_state, reason_code, occurred_at
        ) VALUES (
            pg_catalog.gen_random_uuid(), stored_job_id, NULL, 'queued',
            'job_enqueued', pg_catalog.clock_timestamp()
        );
        RETURN stored_job_id;
    END IF;

    SELECT job_id, candidate_set_fingerprint, candidate_ids,
           delivered_answer_provenance, composition_state,
           evidence_reference_kind, deterministic_plan_id,
           deterministic_plan_version, deterministic_evidence_span_ids,
           deterministic_contribution_retained
    INTO stored_job_id, stored_fingerprint, stored_candidate_ids,
         stored_provenance, stored_composition_state, stored_evidence_kind,
         stored_plan_id, stored_plan_version, stored_span_ids, stored_retention
    FROM public.gold_star_adjudication_jobs
    WHERE request_id = p_request_id
      AND attempt_ordinal = p_attempt_ordinal
      AND adjudication_kind = 'gold_star_candidate';

    IF stored_fingerprint IS DISTINCT FROM p_candidate_set_fingerprint
       OR stored_candidate_ids IS DISTINCT FROM p_candidate_ids
       OR stored_provenance IS DISTINCT FROM p_delivered_answer_provenance
       OR stored_composition_state IS DISTINCT FROM p_composition_state
       OR stored_evidence_kind IS DISTINCT FROM p_evidence_reference_kind
       OR stored_plan_id IS DISTINCT FROM p_deterministic_plan_id
       OR stored_plan_version IS DISTINCT FROM p_deterministic_plan_version
       OR stored_span_ids IS DISTINCT FROM COALESCE(p_deterministic_evidence_span_ids, '{}')
       OR stored_retention IS DISTINCT FROM p_deterministic_contribution_retained THEN
        RAISE EXCEPTION 'idempotency_key_payload_conflict';
    END IF;
    RETURN stored_job_id;
END;
$enqueue$;

ALTER FUNCTION public.enqueue_gold_star_adjudication_job_v2(
    UUID, CHAR(32), SMALLINT, CHAR(64), TEXT[], TEXT, TEXT,
    TEXT, TEXT, TEXT, TEXT[], TEXT
) OWNER TO gold_star_enqueue_owner;
REVOKE CREATE ON SCHEMA public FROM gold_star_enqueue_owner;

REVOKE ALL ON FUNCTION public.enqueue_gold_star_adjudication_job_v2(
    UUID, CHAR(32), SMALLINT, CHAR(64), TEXT[], TEXT, TEXT,
    TEXT, TEXT, TEXT, TEXT[], TEXT
) FROM PUBLIC, gold_star_worker;
GRANT EXECUTE ON FUNCTION public.enqueue_gold_star_adjudication_job_v2(
    UUID, CHAR(32), SMALLINT, CHAR(64), TEXT[], TEXT, TEXT,
    TEXT, TEXT, TEXT, TEXT[], TEXT
) TO gold_star_web_enqueue;

-- Worker remains claim/complete only. No web principal gets table access.
REVOKE ALL ON TABLE public.gold_star_adjudication_jobs,
    public.gold_star_adjudication_results,
    public.provider_capacity_reservations,
    public.gold_star_adjudication_events
FROM gold_star_web_enqueue, gold_star_worker;

COMMIT;

           OR span_id = ANY(seen) THEN
            RETURN FALSE;
        END IF;
        seen := pg_catalog.array_append(seen, span_id);
    END LOOP;
    RETURN TRUE;
END;
$validate$;

ALTER TABLE public.gold_star_adjudication_jobs
    DROP CONSTRAINT IF EXISTS gold_star_evidence_reference_contract;
ALTER TABLE public.gold_star_adjudication_jobs
    ADD CONSTRAINT gold_star_evidence_reference_contract CHECK (
        evidence_reference_kind IN ('provider_delivered', 'deterministic_registered', 'unavailable')
        AND deterministic_contribution_retained IN ('retained', 'not_retained', 'not_verified', 'not_applicable')
        AND cardinality(deterministic_evidence_span_ids) <= 16
        AND (
            (
                evidence_reference_kind = 'deterministic_registered'
                AND deterministic_plan_id IS NOT NULL
                AND deterministic_plan_id ~ '^[a-z0-9]+(_[a-z0-9]+)*_v[1-9][0-9]*$'
                AND deterministic_plan_version IS NOT NULL
                AND deterministic_plan_version ~ '^[1-9][0-9]*$'
                AND deterministic_plan_id ~ ('_v' || deterministic_plan_version || '$')
                AND cardinality(deterministic_evidence_span_ids) BETWEEN 1 AND 16
                AND public.gold_star_valid_deterministic_span_ids(
                    deterministic_plan_id, deterministic_evidence_span_ids
                )
                AND deterministic_contribution_retained IN ('retained', 'not_retained', 'not_verified')
            )
            OR
            (
                evidence_reference_kind IN ('provider_delivered', 'unavailable')
                AND deterministic_plan_id IS NULL
                AND deterministic_plan_version IS NULL
                AND cardinality(deterministic_evidence_span_ids) = 0
                AND deterministic_contribution_retained = 'not_applicable'
            )
        )
    );

-- Existing rows without reconstructable references are terminally ineligible;
-- do not let the worker spend provider capacity on evidence that cannot be rebuilt.
WITH ineligible AS (
    UPDATE public.gold_star_adjudication_jobs
    SET adjudication_state = 'not_eligible',
        completed_at = pg_catalog.clock_timestamp(),
        updated_at = pg_catalog.clock_timestamp()
    WHERE evidence_reference_kind = 'unavailable'
      AND adjudication_state = 'queued'
    RETURNING job_id
)
INSERT INTO public.gold_star_adjudication_events (
    event_id, job_id, previous_state, new_state, reason_code, occurred_at
)
SELECT pg_catalog.gen_random_uuid(), job_id, 'queued', 'not_eligible',
       'durable_evidence_unavailable', pg_catalog.clock_timestamp()
FROM ineligible;

-- Replace the v2 claim signature so workers receive the exact persisted evidence package.
DROP FUNCTION public.claim_gold_star_adjudication_jobs_v2(INTEGER, INTEGER);
CREATE FUNCTION public.claim_gold_star_adjudication_jobs_v2(
    p_limit INTEGER DEFAULT 1,
    p_lease_seconds INTEGER DEFAULT 120
)
RETURNS TABLE (
    job_id UUID,
    request_id CHAR(32),
    candidate_ids TEXT[],
    delivered_answer_provenance TEXT,
    composition_state TEXT,
    evidence_reference_kind TEXT,
    deterministic_plan_id TEXT,
    deterministic_plan_version TEXT,
    deterministic_evidence_span_ids TEXT[],
    deterministic_contribution_retained TEXT,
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
          AND j.evidence_reference_kind <> 'unavailable'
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
                  j.evidence_reference_kind, j.deterministic_plan_id,
                  j.deterministic_plan_version, j.deterministic_evidence_span_ids,
                  j.deterministic_contribution_retained,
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
           c.evidence_reference_kind, c.deterministic_plan_id,
           c.deterministic_plan_version, c.deterministic_evidence_span_ids,
           c.deterministic_contribution_retained,
           c.attempt_count, c.lease_expires_at, t.raw_token
    FROM claimed AS c
    JOIN tokenized AS t ON t.job_id = c.job_id
    JOIN logged AS l ON l.job_id = c.job_id;
END;
$claim$;

-- DROP/CREATE resets ownership and ACLs; restore the restricted definer owner explicitly.
GRANT CREATE ON SCHEMA public TO gold_star_ledger_owner;
ALTER FUNCTION public.claim_gold_star_adjudication_jobs_v2(INTEGER, INTEGER)
    OWNER TO gold_star_ledger_owner;
REVOKE CREATE ON SCHEMA public FROM gold_star_ledger_owner;
REVOKE ALL ON FUNCTION public.claim_gold_star_adjudication_jobs_v2(INTEGER, INTEGER)
    FROM PUBLIC;
GRANT EXECUTE ON FUNCTION public.claim_gold_star_adjudication_jobs_v2(INTEGER, INTEGER)
    TO gold_star_worker;

GRANT USAGE ON SCHEMA public TO gold_star_enqueue_owner, gold_star_web_enqueue;
GRANT CREATE ON SCHEMA public TO gold_star_enqueue_owner;
GRANT INSERT (
    job_id, request_id, attempt_ordinal, candidate_set_fingerprint,
    candidate_ids, delivered_answer_provenance, composition_state,
    evidence_reference_kind, deterministic_plan_id, deterministic_plan_version,
    deterministic_evidence_span_ids, deterministic_contribution_retained,
    adjudication_state
) ON TABLE public.gold_star_adjudication_jobs TO gold_star_enqueue_owner;
GRANT SELECT (
    job_id, request_id, attempt_ordinal, candidate_set_fingerprint,
    candidate_ids, delivered_answer_provenance, composition_state, adjudication_kind,
    evidence_reference_kind, deterministic_plan_id, deterministic_plan_version,
    deterministic_evidence_span_ids, deterministic_contribution_retained
) ON TABLE public.gold_star_adjudication_jobs TO gold_star_enqueue_owner;
GRANT INSERT (
    event_id, job_id, previous_state, new_state, reason_code, occurred_at
) ON TABLE public.gold_star_adjudication_events TO gold_star_enqueue_owner;
GRANT SELECT (job_id) ON TABLE public.gold_star_adjudication_events
    TO gold_star_enqueue_owner;

CREATE OR REPLACE FUNCTION public.enqueue_gold_star_adjudication_job_v2(
    p_job_id UUID,
    p_request_id CHAR(32),
    p_attempt_ordinal SMALLINT,
    p_candidate_set_fingerprint CHAR(64),
    p_candidate_ids TEXT[],
    p_delivered_answer_provenance TEXT,
    p_composition_state TEXT,
    p_evidence_reference_kind TEXT,
    p_deterministic_plan_id TEXT DEFAULT NULL,
    p_deterministic_plan_version TEXT DEFAULT NULL,
    p_deterministic_evidence_span_ids TEXT[] DEFAULT '{}',
    p_deterministic_contribution_retained TEXT DEFAULT 'not_applicable'
)
RETURNS UUID
LANGUAGE plpgsql
SECURITY DEFINER
SET search_path = pg_catalog
AS $enqueue$
DECLARE
    stored_job_id UUID;
    stored_fingerprint CHAR(64);
    stored_candidate_ids TEXT[];
    stored_provenance TEXT;
    stored_composition_state TEXT;
    stored_evidence_kind TEXT;
    stored_plan_id TEXT;
    stored_plan_version TEXT;
    stored_span_ids TEXT[];
    stored_retention TEXT;
BEGIN
    IF p_job_id IS NULL THEN
        RAISE EXCEPTION 'job_id_required';
    END IF;
    IF p_evidence_reference_kind IS NULL OR p_evidence_reference_kind NOT IN (
        'provider_delivered', 'deterministic_registered'
    ) THEN
        RAISE EXCEPTION 'evidence_reference_not_enqueue_eligible';
    END IF;
    IF p_evidence_reference_kind = 'deterministic_registered'
       AND p_deterministic_contribution_retained <> 'retained' THEN
        RAISE EXCEPTION 'deterministic_evidence_not_retained';
    END IF;

    INSERT INTO public.gold_star_adjudication_jobs (
        job_id, request_id, attempt_ordinal, candidate_set_fingerprint,
        candidate_ids, delivered_answer_provenance, composition_state,
        evidence_reference_kind, deterministic_plan_id, deterministic_plan_version,
        deterministic_evidence_span_ids, deterministic_contribution_retained,
        adjudication_state
    ) VALUES (
        p_job_id, p_request_id, p_attempt_ordinal, p_candidate_set_fingerprint,
        p_candidate_ids, p_delivered_answer_provenance, p_composition_state,
        p_evidence_reference_kind, p_deterministic_plan_id, p_deterministic_plan_version,
        COALESCE(p_deterministic_evidence_span_ids, '{}'),
        p_deterministic_contribution_retained, 'queued'
    )
    ON CONFLICT (request_id, attempt_ordinal, adjudication_kind) DO NOTHING
    RETURNING job_id INTO stored_job_id;

    IF FOUND THEN
        INSERT INTO public.gold_star_adjudication_events (
            event_id, job_id, previous_state, new_state, reason_code, occurred_at
        ) VALUES (
            pg_catalog.gen_random_uuid(), stored_job_id, NULL, 'queued',
            'job_enqueued', pg_catalog.clock_timestamp()
        );
        RETURN stored_job_id;
    END IF;

    SELECT job_id, candidate_set_fingerprint, candidate_ids,
           delivered_answer_provenance, composition_state,
           evidence_reference_kind, deterministic_plan_id,
           deterministic_plan_version, deterministic_evidence_span_ids,
           deterministic_contribution_retained
    INTO stored_job_id, stored_fingerprint, stored_candidate_ids,
         stored_provenance, stored_composition_state, stored_evidence_kind,
         stored_plan_id, stored_plan_version, stored_span_ids, stored_retention
    FROM public.gold_star_adjudication_jobs
    WHERE request_id = p_request_id
      AND attempt_ordinal = p_attempt_ordinal
      AND adjudication_kind = 'gold_star_candidate';

    IF stored_fingerprint IS DISTINCT FROM p_candidate_set_fingerprint
       OR stored_candidate_ids IS DISTINCT FROM p_candidate_ids
       OR stored_provenance IS DISTINCT FROM p_delivered_answer_provenance
       OR stored_composition_state IS DISTINCT FROM p_composition_state
       OR stored_evidence_kind IS DISTINCT FROM p_evidence_reference_kind
       OR stored_plan_id IS DISTINCT FROM p_deterministic_plan_id
       OR stored_plan_version IS DISTINCT FROM p_deterministic_plan_version
       OR stored_span_ids IS DISTINCT FROM COALESCE(p_deterministic_evidence_span_ids, '{}')
       OR stored_retention IS DISTINCT FROM p_deterministic_contribution_retained THEN
        RAISE EXCEPTION 'idempotency_key_payload_conflict';
    END IF;
    RETURN stored_job_id;
END;
$enqueue$;

ALTER FUNCTION public.enqueue_gold_star_adjudication_job_v2(
    UUID, CHAR(32), SMALLINT, CHAR(64), TEXT[], TEXT, TEXT,
    TEXT, TEXT, TEXT, TEXT[], TEXT
) OWNER TO gold_star_enqueue_owner;
REVOKE CREATE ON SCHEMA public FROM gold_star_enqueue_owner;

REVOKE ALL ON FUNCTION public.enqueue_gold_star_adjudication_job_v2(
    UUID, CHAR(32), SMALLINT, CHAR(64), TEXT[], TEXT, TEXT,
    TEXT, TEXT, TEXT, TEXT[], TEXT
) FROM PUBLIC, gold_star_worker;
GRANT EXECUTE ON FUNCTION public.enqueue_gold_star_adjudication_job_v2(
    UUID, CHAR(32), SMALLINT, CHAR(64), TEXT[], TEXT, TEXT,
    TEXT, TEXT, TEXT, TEXT[], TEXT
) TO gold_star_web_enqueue;

-- Worker remains claim/complete only. No web principal gets table access.
REVOKE ALL ON TABLE public.gold_star_adjudication_jobs,
    public.gold_star_adjudication_results,
    public.provider_capacity_reservations,
    public.gold_star_adjudication_events
FROM gold_star_web_enqueue, gold_star_worker;

COMMIT;
 THEN
            RETURN FALSE;
        END IF;
        seen := pg_catalog.array_append(seen, span_id);
    END LOOP;
    RETURN TRUE;
END;
$validate$;

REVOKE ALL ON FUNCTION public.gold_star_valid_deterministic_span_ids(TEXT, TEXT[])
    FROM PUBLIC;
GRANT EXECUTE ON FUNCTION public.gold_star_valid_deterministic_span_ids(TEXT, TEXT[])
    TO gold_star_enqueue_owner, gold_star_ledger_owner;

ALTER TABLE public.gold_star_adjudication_jobs
    DROP CONSTRAINT IF EXISTS gold_star_evidence_reference_contract;
ALTER TABLE public.gold_star_adjudication_jobs
    ADD CONSTRAINT gold_star_evidence_reference_contract CHECK (
        evidence_reference_kind IN ('provider_delivered', 'deterministic_registered', 'unavailable')
        AND deterministic_contribution_retained IN ('retained', 'not_retained', 'not_verified', 'not_applicable')
        AND cardinality(deterministic_evidence_span_ids) <= 16
        AND (
            (
                evidence_reference_kind = 'deterministic_registered'
                AND deterministic_plan_id IS NOT NULL
                AND deterministic_plan_id ~ '^[a-z0-9]+(_[a-z0-9]+)*_v[1-9][0-9]*$'
                AND deterministic_plan_version IS NOT NULL
                AND deterministic_plan_version ~ '^[1-9][0-9]*$'
                AND deterministic_plan_id ~ ('_v' || deterministic_plan_version || '$')
                AND cardinality(deterministic_evidence_span_ids) BETWEEN 1 AND 16
                AND public.gold_star_valid_deterministic_span_ids(
                    deterministic_plan_id, deterministic_evidence_span_ids
                )
                AND deterministic_contribution_retained IN ('retained', 'not_retained', 'not_verified')
            )
            OR
            (
                evidence_reference_kind IN ('provider_delivered', 'unavailable')
                AND deterministic_plan_id IS NULL
                AND deterministic_plan_version IS NULL
                AND cardinality(deterministic_evidence_span_ids) = 0
                AND deterministic_contribution_retained = 'not_applicable'
            )
        )
    );

-- Existing rows without reconstructable references are terminally ineligible;
-- do not let the worker spend provider capacity on evidence that cannot be rebuilt.
WITH ineligible AS (
    UPDATE public.gold_star_adjudication_jobs
    SET adjudication_state = 'not_eligible',
        completed_at = pg_catalog.clock_timestamp(),
        updated_at = pg_catalog.clock_timestamp()
    WHERE evidence_reference_kind = 'unavailable'
      AND adjudication_state = 'queued'
    RETURNING job_id
)
INSERT INTO public.gold_star_adjudication_events (
    event_id, job_id, previous_state, new_state, reason_code, occurred_at
)
SELECT pg_catalog.gen_random_uuid(), job_id, 'queued', 'not_eligible',
       'durable_evidence_unavailable', pg_catalog.clock_timestamp()
FROM ineligible;

-- Replace the v2 claim signature so workers receive the exact persisted evidence package.
DROP FUNCTION public.claim_gold_star_adjudication_jobs_v2(INTEGER, INTEGER);
CREATE FUNCTION public.claim_gold_star_adjudication_jobs_v2(
    p_limit INTEGER DEFAULT 1,
    p_lease_seconds INTEGER DEFAULT 120
)
RETURNS TABLE (
    job_id UUID,
    request_id CHAR(32),
    candidate_ids TEXT[],
    delivered_answer_provenance TEXT,
    composition_state TEXT,
    evidence_reference_kind TEXT,
    deterministic_plan_id TEXT,
    deterministic_plan_version TEXT,
    deterministic_evidence_span_ids TEXT[],
    deterministic_contribution_retained TEXT,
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
          AND j.evidence_reference_kind <> 'unavailable'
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
                  j.evidence_reference_kind, j.deterministic_plan_id,
                  j.deterministic_plan_version, j.deterministic_evidence_span_ids,
                  j.deterministic_contribution_retained,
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
           c.evidence_reference_kind, c.deterministic_plan_id,
           c.deterministic_plan_version, c.deterministic_evidence_span_ids,
           c.deterministic_contribution_retained,
           c.attempt_count, c.lease_expires_at, t.raw_token
    FROM claimed AS c
    JOIN tokenized AS t ON t.job_id = c.job_id
    JOIN logged AS l ON l.job_id = c.job_id;
END;
$claim$;

-- DROP/CREATE resets ownership and ACLs; restore the restricted definer owner explicitly.
GRANT CREATE ON SCHEMA public TO gold_star_ledger_owner;
ALTER FUNCTION public.claim_gold_star_adjudication_jobs_v2(INTEGER, INTEGER)
    OWNER TO gold_star_ledger_owner;
REVOKE CREATE ON SCHEMA public FROM gold_star_ledger_owner;
REVOKE ALL ON FUNCTION public.claim_gold_star_adjudication_jobs_v2(INTEGER, INTEGER)
    FROM PUBLIC;
GRANT EXECUTE ON FUNCTION public.claim_gold_star_adjudication_jobs_v2(INTEGER, INTEGER)
    TO gold_star_worker;

GRANT USAGE ON SCHEMA public TO gold_star_enqueue_owner, gold_star_web_enqueue;
GRANT CREATE ON SCHEMA public TO gold_star_enqueue_owner;
GRANT INSERT (
    job_id, request_id, attempt_ordinal, candidate_set_fingerprint,
    candidate_ids, delivered_answer_provenance, composition_state,
    evidence_reference_kind, deterministic_plan_id, deterministic_plan_version,
    deterministic_evidence_span_ids, deterministic_contribution_retained,
    adjudication_state
) ON TABLE public.gold_star_adjudication_jobs TO gold_star_enqueue_owner;
GRANT SELECT (
    job_id, request_id, attempt_ordinal, candidate_set_fingerprint,
    candidate_ids, delivered_answer_provenance, composition_state, adjudication_kind,
    evidence_reference_kind, deterministic_plan_id, deterministic_plan_version,
    deterministic_evidence_span_ids, deterministic_contribution_retained
) ON TABLE public.gold_star_adjudication_jobs TO gold_star_enqueue_owner;
GRANT INSERT (
    event_id, job_id, previous_state, new_state, reason_code, occurred_at
) ON TABLE public.gold_star_adjudication_events TO gold_star_enqueue_owner;
GRANT SELECT (job_id) ON TABLE public.gold_star_adjudication_events
    TO gold_star_enqueue_owner;

CREATE OR REPLACE FUNCTION public.enqueue_gold_star_adjudication_job_v2(
    p_job_id UUID,
    p_request_id CHAR(32),
    p_attempt_ordinal SMALLINT,
    p_candidate_set_fingerprint CHAR(64),
    p_candidate_ids TEXT[],
    p_delivered_answer_provenance TEXT,
    p_composition_state TEXT,
    p_evidence_reference_kind TEXT,
    p_deterministic_plan_id TEXT DEFAULT NULL,
    p_deterministic_plan_version TEXT DEFAULT NULL,
    p_deterministic_evidence_span_ids TEXT[] DEFAULT '{}',
    p_deterministic_contribution_retained TEXT DEFAULT 'not_applicable'
)
RETURNS UUID
LANGUAGE plpgsql
SECURITY DEFINER
SET search_path = pg_catalog
AS $enqueue$
DECLARE
    stored_job_id UUID;
    stored_fingerprint CHAR(64);
    stored_candidate_ids TEXT[];
    stored_provenance TEXT;
    stored_composition_state TEXT;
    stored_evidence_kind TEXT;
    stored_plan_id TEXT;
    stored_plan_version TEXT;
    stored_span_ids TEXT[];
    stored_retention TEXT;
BEGIN
    IF p_job_id IS NULL THEN
        RAISE EXCEPTION 'job_id_required';
    END IF;
    IF p_evidence_reference_kind IS NULL OR p_evidence_reference_kind NOT IN (
        'provider_delivered', 'deterministic_registered'
    ) THEN
        RAISE EXCEPTION 'evidence_reference_not_enqueue_eligible';
    END IF;
    IF p_evidence_reference_kind = 'deterministic_registered'
       AND p_deterministic_contribution_retained <> 'retained' THEN
        RAISE EXCEPTION 'deterministic_evidence_not_retained';
    END IF;

    INSERT INTO public.gold_star_adjudication_jobs (
        job_id, request_id, attempt_ordinal, candidate_set_fingerprint,
        candidate_ids, delivered_answer_provenance, composition_state,
        evidence_reference_kind, deterministic_plan_id, deterministic_plan_version,
        deterministic_evidence_span_ids, deterministic_contribution_retained,
        adjudication_state
    ) VALUES (
        p_job_id, p_request_id, p_attempt_ordinal, p_candidate_set_fingerprint,
        p_candidate_ids, p_delivered_answer_provenance, p_composition_state,
        p_evidence_reference_kind, p_deterministic_plan_id, p_deterministic_plan_version,
        COALESCE(p_deterministic_evidence_span_ids, '{}'),
        p_deterministic_contribution_retained, 'queued'
    )
    ON CONFLICT (request_id, attempt_ordinal, adjudication_kind) DO NOTHING
    RETURNING job_id INTO stored_job_id;

    IF FOUND THEN
        INSERT INTO public.gold_star_adjudication_events (
            event_id, job_id, previous_state, new_state, reason_code, occurred_at
        ) VALUES (
            pg_catalog.gen_random_uuid(), stored_job_id, NULL, 'queued',
            'job_enqueued', pg_catalog.clock_timestamp()
        );
        RETURN stored_job_id;
    END IF;

    SELECT job_id, candidate_set_fingerprint, candidate_ids,
           delivered_answer_provenance, composition_state,
           evidence_reference_kind, deterministic_plan_id,
           deterministic_plan_version, deterministic_evidence_span_ids,
           deterministic_contribution_retained
    INTO stored_job_id, stored_fingerprint, stored_candidate_ids,
         stored_provenance, stored_composition_state, stored_evidence_kind,
         stored_plan_id, stored_plan_version, stored_span_ids, stored_retention
    FROM public.gold_star_adjudication_jobs
    WHERE request_id = p_request_id
      AND attempt_ordinal = p_attempt_ordinal
      AND adjudication_kind = 'gold_star_candidate';

    IF stored_fingerprint IS DISTINCT FROM p_candidate_set_fingerprint
       OR stored_candidate_ids IS DISTINCT FROM p_candidate_ids
       OR stored_provenance IS DISTINCT FROM p_delivered_answer_provenance
       OR stored_composition_state IS DISTINCT FROM p_composition_state
       OR stored_evidence_kind IS DISTINCT FROM p_evidence_reference_kind
       OR stored_plan_id IS DISTINCT FROM p_deterministic_plan_id
       OR stored_plan_version IS DISTINCT FROM p_deterministic_plan_version
       OR stored_span_ids IS DISTINCT FROM COALESCE(p_deterministic_evidence_span_ids, '{}')
       OR stored_retention IS DISTINCT FROM p_deterministic_contribution_retained THEN
        RAISE EXCEPTION 'idempotency_key_payload_conflict';
    END IF;
    RETURN stored_job_id;
END;
$enqueue$;

ALTER FUNCTION public.enqueue_gold_star_adjudication_job_v2(
    UUID, CHAR(32), SMALLINT, CHAR(64), TEXT[], TEXT, TEXT,
    TEXT, TEXT, TEXT, TEXT[], TEXT
) OWNER TO gold_star_enqueue_owner;
REVOKE CREATE ON SCHEMA public FROM gold_star_enqueue_owner;

REVOKE ALL ON FUNCTION public.enqueue_gold_star_adjudication_job_v2(
    UUID, CHAR(32), SMALLINT, CHAR(64), TEXT[], TEXT, TEXT,
    TEXT, TEXT, TEXT, TEXT[], TEXT
) FROM PUBLIC, gold_star_worker;
GRANT EXECUTE ON FUNCTION public.enqueue_gold_star_adjudication_job_v2(
    UUID, CHAR(32), SMALLINT, CHAR(64), TEXT[], TEXT, TEXT,
    TEXT, TEXT, TEXT, TEXT[], TEXT
) TO gold_star_web_enqueue;

-- Worker remains claim/complete only. No web principal gets table access.
REVOKE ALL ON TABLE public.gold_star_adjudication_jobs,
    public.gold_star_adjudication_results,
    public.provider_capacity_reservations,
    public.gold_star_adjudication_events
FROM gold_star_web_enqueue, gold_star_worker;

COMMIT;

           OR span_id = ANY(seen) THEN
            RETURN FALSE;
        END IF;
        seen := pg_catalog.array_append(seen, span_id);
    END LOOP;
    RETURN TRUE;
END;
$validate$;

ALTER TABLE public.gold_star_adjudication_jobs
    DROP CONSTRAINT IF EXISTS gold_star_evidence_reference_contract;
ALTER TABLE public.gold_star_adjudication_jobs
    ADD CONSTRAINT gold_star_evidence_reference_contract CHECK (
        evidence_reference_kind IN ('provider_delivered', 'deterministic_registered', 'unavailable')
        AND deterministic_contribution_retained IN ('retained', 'not_retained', 'not_verified', 'not_applicable')
        AND cardinality(deterministic_evidence_span_ids) <= 16
        AND (
            (
                evidence_reference_kind = 'deterministic_registered'
                AND deterministic_plan_id IS NOT NULL
                AND deterministic_plan_id ~ '^[a-z0-9]+(_[a-z0-9]+)*_v[1-9][0-9]*$'
                AND deterministic_plan_version IS NOT NULL
                AND deterministic_plan_version ~ '^[1-9][0-9]*$'
                AND deterministic_plan_id ~ ('_v' || deterministic_plan_version || '$')
                AND cardinality(deterministic_evidence_span_ids) BETWEEN 1 AND 16
                AND public.gold_star_valid_deterministic_span_ids(
                    deterministic_plan_id, deterministic_evidence_span_ids
                )
                AND deterministic_contribution_retained IN ('retained', 'not_retained', 'not_verified')
            )
            OR
            (
                evidence_reference_kind IN ('provider_delivered', 'unavailable')
                AND deterministic_plan_id IS NULL
                AND deterministic_plan_version IS NULL
                AND cardinality(deterministic_evidence_span_ids) = 0
                AND deterministic_contribution_retained = 'not_applicable'
            )
        )
    );

-- Existing rows without reconstructable references are terminally ineligible;
-- do not let the worker spend provider capacity on evidence that cannot be rebuilt.
WITH ineligible AS (
    UPDATE public.gold_star_adjudication_jobs
    SET adjudication_state = 'not_eligible',
        completed_at = pg_catalog.clock_timestamp(),
        updated_at = pg_catalog.clock_timestamp()
    WHERE evidence_reference_kind = 'unavailable'
      AND adjudication_state = 'queued'
    RETURNING job_id
)
INSERT INTO public.gold_star_adjudication_events (
    event_id, job_id, previous_state, new_state, reason_code, occurred_at
)
SELECT pg_catalog.gen_random_uuid(), job_id, 'queued', 'not_eligible',
       'durable_evidence_unavailable', pg_catalog.clock_timestamp()
FROM ineligible;

-- Replace the v2 claim signature so workers receive the exact persisted evidence package.
DROP FUNCTION public.claim_gold_star_adjudication_jobs_v2(INTEGER, INTEGER);
CREATE FUNCTION public.claim_gold_star_adjudication_jobs_v2(
    p_limit INTEGER DEFAULT 1,
    p_lease_seconds INTEGER DEFAULT 120
)
RETURNS TABLE (
    job_id UUID,
    request_id CHAR(32),
    candidate_ids TEXT[],
    delivered_answer_provenance TEXT,
    composition_state TEXT,
    evidence_reference_kind TEXT,
    deterministic_plan_id TEXT,
    deterministic_plan_version TEXT,
    deterministic_evidence_span_ids TEXT[],
    deterministic_contribution_retained TEXT,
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
          AND j.evidence_reference_kind <> 'unavailable'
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
                  j.evidence_reference_kind, j.deterministic_plan_id,
                  j.deterministic_plan_version, j.deterministic_evidence_span_ids,
                  j.deterministic_contribution_retained,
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
           c.evidence_reference_kind, c.deterministic_plan_id,
           c.deterministic_plan_version, c.deterministic_evidence_span_ids,
           c.deterministic_contribution_retained,
           c.attempt_count, c.lease_expires_at, t.raw_token
    FROM claimed AS c
    JOIN tokenized AS t ON t.job_id = c.job_id
    JOIN logged AS l ON l.job_id = c.job_id;
END;
$claim$;

-- DROP/CREATE resets ownership and ACLs; restore the restricted definer owner explicitly.
GRANT CREATE ON SCHEMA public TO gold_star_ledger_owner;
ALTER FUNCTION public.claim_gold_star_adjudication_jobs_v2(INTEGER, INTEGER)
    OWNER TO gold_star_ledger_owner;
REVOKE CREATE ON SCHEMA public FROM gold_star_ledger_owner;
REVOKE ALL ON FUNCTION public.claim_gold_star_adjudication_jobs_v2(INTEGER, INTEGER)
    FROM PUBLIC;
GRANT EXECUTE ON FUNCTION public.claim_gold_star_adjudication_jobs_v2(INTEGER, INTEGER)
    TO gold_star_worker;

GRANT USAGE ON SCHEMA public TO gold_star_enqueue_owner, gold_star_web_enqueue;
GRANT CREATE ON SCHEMA public TO gold_star_enqueue_owner;
GRANT INSERT (
    job_id, request_id, attempt_ordinal, candidate_set_fingerprint,
    candidate_ids, delivered_answer_provenance, composition_state,
    evidence_reference_kind, deterministic_plan_id, deterministic_plan_version,
    deterministic_evidence_span_ids, deterministic_contribution_retained,
    adjudication_state
) ON TABLE public.gold_star_adjudication_jobs TO gold_star_enqueue_owner;
GRANT SELECT (
    job_id, request_id, attempt_ordinal, candidate_set_fingerprint,
    candidate_ids, delivered_answer_provenance, composition_state, adjudication_kind,
    evidence_reference_kind, deterministic_plan_id, deterministic_plan_version,
    deterministic_evidence_span_ids, deterministic_contribution_retained
) ON TABLE public.gold_star_adjudication_jobs TO gold_star_enqueue_owner;
GRANT INSERT (
    event_id, job_id, previous_state, new_state, reason_code, occurred_at
) ON TABLE public.gold_star_adjudication_events TO gold_star_enqueue_owner;
GRANT SELECT (job_id) ON TABLE public.gold_star_adjudication_events
    TO gold_star_enqueue_owner;

CREATE OR REPLACE FUNCTION public.enqueue_gold_star_adjudication_job_v2(
    p_job_id UUID,
    p_request_id CHAR(32),
    p_attempt_ordinal SMALLINT,
    p_candidate_set_fingerprint CHAR(64),
    p_candidate_ids TEXT[],
    p_delivered_answer_provenance TEXT,
    p_composition_state TEXT,
    p_evidence_reference_kind TEXT,
    p_deterministic_plan_id TEXT DEFAULT NULL,
    p_deterministic_plan_version TEXT DEFAULT NULL,
    p_deterministic_evidence_span_ids TEXT[] DEFAULT '{}',
    p_deterministic_contribution_retained TEXT DEFAULT 'not_applicable'
)
RETURNS UUID
LANGUAGE plpgsql
SECURITY DEFINER
SET search_path = pg_catalog
AS $enqueue$
DECLARE
    stored_job_id UUID;
    stored_fingerprint CHAR(64);
    stored_candidate_ids TEXT[];
    stored_provenance TEXT;
    stored_composition_state TEXT;
    stored_evidence_kind TEXT;
    stored_plan_id TEXT;
    stored_plan_version TEXT;
    stored_span_ids TEXT[];
    stored_retention TEXT;
BEGIN
    IF p_job_id IS NULL THEN
        RAISE EXCEPTION 'job_id_required';
    END IF;
    IF p_evidence_reference_kind IS NULL OR p_evidence_reference_kind NOT IN (
        'provider_delivered', 'deterministic_registered'
    ) THEN
        RAISE EXCEPTION 'evidence_reference_not_enqueue_eligible';
    END IF;
    IF p_evidence_reference_kind = 'deterministic_registered'
       AND p_deterministic_contribution_retained <> 'retained' THEN
        RAISE EXCEPTION 'deterministic_evidence_not_retained';
    END IF;

    INSERT INTO public.gold_star_adjudication_jobs (
        job_id, request_id, attempt_ordinal, candidate_set_fingerprint,
        candidate_ids, delivered_answer_provenance, composition_state,
        evidence_reference_kind, deterministic_plan_id, deterministic_plan_version,
        deterministic_evidence_span_ids, deterministic_contribution_retained,
        adjudication_state
    ) VALUES (
        p_job_id, p_request_id, p_attempt_ordinal, p_candidate_set_fingerprint,
        p_candidate_ids, p_delivered_answer_provenance, p_composition_state,
        p_evidence_reference_kind, p_deterministic_plan_id, p_deterministic_plan_version,
        COALESCE(p_deterministic_evidence_span_ids, '{}'),
        p_deterministic_contribution_retained, 'queued'
    )
    ON CONFLICT (request_id, attempt_ordinal, adjudication_kind) DO NOTHING
    RETURNING job_id INTO stored_job_id;

    IF FOUND THEN
        INSERT INTO public.gold_star_adjudication_events (
            event_id, job_id, previous_state, new_state, reason_code, occurred_at
        ) VALUES (
            pg_catalog.gen_random_uuid(), stored_job_id, NULL, 'queued',
            'job_enqueued', pg_catalog.clock_timestamp()
        );
        RETURN stored_job_id;
    END IF;

    SELECT job_id, candidate_set_fingerprint, candidate_ids,
           delivered_answer_provenance, composition_state,
           evidence_reference_kind, deterministic_plan_id,
           deterministic_plan_version, deterministic_evidence_span_ids,
           deterministic_contribution_retained
    INTO stored_job_id, stored_fingerprint, stored_candidate_ids,
         stored_provenance, stored_composition_state, stored_evidence_kind,
         stored_plan_id, stored_plan_version, stored_span_ids, stored_retention
    FROM public.gold_star_adjudication_jobs
    WHERE request_id = p_request_id
      AND attempt_ordinal = p_attempt_ordinal
      AND adjudication_kind = 'gold_star_candidate';

    IF stored_fingerprint IS DISTINCT FROM p_candidate_set_fingerprint
       OR stored_candidate_ids IS DISTINCT FROM p_candidate_ids
       OR stored_provenance IS DISTINCT FROM p_delivered_answer_provenance
       OR stored_composition_state IS DISTINCT FROM p_composition_state
       OR stored_evidence_kind IS DISTINCT FROM p_evidence_reference_kind
       OR stored_plan_id IS DISTINCT FROM p_deterministic_plan_id
       OR stored_plan_version IS DISTINCT FROM p_deterministic_plan_version
       OR stored_span_ids IS DISTINCT FROM COALESCE(p_deterministic_evidence_span_ids, '{}')
       OR stored_retention IS DISTINCT FROM p_deterministic_contribution_retained THEN
        RAISE EXCEPTION 'idempotency_key_payload_conflict';
    END IF;
    RETURN stored_job_id;
END;
$enqueue$;

ALTER FUNCTION public.enqueue_gold_star_adjudication_job_v2(
    UUID, CHAR(32), SMALLINT, CHAR(64), TEXT[], TEXT, TEXT,
    TEXT, TEXT, TEXT, TEXT[], TEXT
) OWNER TO gold_star_enqueue_owner;
REVOKE CREATE ON SCHEMA public FROM gold_star_enqueue_owner;

REVOKE ALL ON FUNCTION public.enqueue_gold_star_adjudication_job_v2(
    UUID, CHAR(32), SMALLINT, CHAR(64), TEXT[], TEXT, TEXT,
    TEXT, TEXT, TEXT, TEXT[], TEXT
) FROM PUBLIC, gold_star_worker;
GRANT EXECUTE ON FUNCTION public.enqueue_gold_star_adjudication_job_v2(
    UUID, CHAR(32), SMALLINT, CHAR(64), TEXT[], TEXT, TEXT,
    TEXT, TEXT, TEXT, TEXT[], TEXT
) TO gold_star_web_enqueue;

-- Worker remains claim/complete only. No web principal gets table access.
REVOKE ALL ON TABLE public.gold_star_adjudication_jobs,
    public.gold_star_adjudication_results,
    public.provider_capacity_reservations,
    public.gold_star_adjudication_events
FROM gold_star_web_enqueue, gold_star_worker;

COMMIT;
 THEN
            RETURN FALSE;
        END IF;
        seen := pg_catalog.array_append(seen, span_id);
    END LOOP;
    RETURN TRUE;
END;
$validate$;

ALTER TABLE public.gold_star_adjudication_jobs
    DROP CONSTRAINT IF EXISTS gold_star_evidence_reference_contract;
ALTER TABLE public.gold_star_adjudication_jobs
    ADD CONSTRAINT gold_star_evidence_reference_contract CHECK (
        evidence_reference_kind IN ('provider_delivered', 'deterministic_registered', 'unavailable')
        AND deterministic_contribution_retained IN ('retained', 'not_retained', 'not_verified', 'not_applicable')
        AND cardinality(deterministic_evidence_span_ids) <= 16
        AND (
            (
                evidence_reference_kind = 'deterministic_registered'
                AND deterministic_plan_id IS NOT NULL
                AND deterministic_plan_id ~ '^[a-z0-9]+(_[a-z0-9]+)*_v[1-9][0-9]*$'
                AND deterministic_plan_version IS NOT NULL
                AND deterministic_plan_version ~ '^[1-9][0-9]*$'
                AND deterministic_plan_id ~ ('_v' || deterministic_plan_version || '$')
                AND cardinality(deterministic_evidence_span_ids) BETWEEN 1 AND 16
                AND public.gold_star_valid_deterministic_span_ids(
                    deterministic_plan_id, deterministic_evidence_span_ids
                )
                AND deterministic_contribution_retained IN ('retained', 'not_retained', 'not_verified')
            )
            OR
            (
                evidence_reference_kind IN ('provider_delivered', 'unavailable')
                AND deterministic_plan_id IS NULL
                AND deterministic_plan_version IS NULL
                AND cardinality(deterministic_evidence_span_ids) = 0
                AND deterministic_contribution_retained = 'not_applicable'
            )
        )
    );

-- Existing rows without reconstructable references are terminally ineligible;
-- do not let the worker spend provider capacity on evidence that cannot be rebuilt.
WITH ineligible AS (
    UPDATE public.gold_star_adjudication_jobs
    SET adjudication_state = 'not_eligible',
        completed_at = pg_catalog.clock_timestamp(),
        updated_at = pg_catalog.clock_timestamp()
    WHERE evidence_reference_kind = 'unavailable'
      AND adjudication_state = 'queued'
    RETURNING job_id
)
INSERT INTO public.gold_star_adjudication_events (
    event_id, job_id, previous_state, new_state, reason_code, occurred_at
)
SELECT pg_catalog.gen_random_uuid(), job_id, 'queued', 'not_eligible',
       'durable_evidence_unavailable', pg_catalog.clock_timestamp()
FROM ineligible;

-- Replace the v2 claim signature so workers receive the exact persisted evidence package.
DROP FUNCTION public.claim_gold_star_adjudication_jobs_v2(INTEGER, INTEGER);
CREATE FUNCTION public.claim_gold_star_adjudication_jobs_v2(
    p_limit INTEGER DEFAULT 1,
    p_lease_seconds INTEGER DEFAULT 120
)
RETURNS TABLE (
    job_id UUID,
    request_id CHAR(32),
    candidate_ids TEXT[],
    delivered_answer_provenance TEXT,
    composition_state TEXT,
    evidence_reference_kind TEXT,
    deterministic_plan_id TEXT,
    deterministic_plan_version TEXT,
    deterministic_evidence_span_ids TEXT[],
    deterministic_contribution_retained TEXT,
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
          AND j.evidence_reference_kind <> 'unavailable'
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
                  j.evidence_reference_kind, j.deterministic_plan_id,
                  j.deterministic_plan_version, j.deterministic_evidence_span_ids,
                  j.deterministic_contribution_retained,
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
           c.evidence_reference_kind, c.deterministic_plan_id,
           c.deterministic_plan_version, c.deterministic_evidence_span_ids,
           c.deterministic_contribution_retained,
           c.attempt_count, c.lease_expires_at, t.raw_token
    FROM claimed AS c
    JOIN tokenized AS t ON t.job_id = c.job_id
    JOIN logged AS l ON l.job_id = c.job_id;
END;
$claim$;

-- DROP/CREATE resets ownership and ACLs; restore the restricted definer owner explicitly.
GRANT CREATE ON SCHEMA public TO gold_star_ledger_owner;
ALTER FUNCTION public.claim_gold_star_adjudication_jobs_v2(INTEGER, INTEGER)
    OWNER TO gold_star_ledger_owner;
REVOKE CREATE ON SCHEMA public FROM gold_star_ledger_owner;
REVOKE ALL ON FUNCTION public.claim_gold_star_adjudication_jobs_v2(INTEGER, INTEGER)
    FROM PUBLIC;
GRANT EXECUTE ON FUNCTION public.claim_gold_star_adjudication_jobs_v2(INTEGER, INTEGER)
    TO gold_star_worker;

GRANT USAGE ON SCHEMA public TO gold_star_enqueue_owner, gold_star_web_enqueue;
GRANT CREATE ON SCHEMA public TO gold_star_enqueue_owner;
GRANT INSERT (
    job_id, request_id, attempt_ordinal, candidate_set_fingerprint,
    candidate_ids, delivered_answer_provenance, composition_state,
    evidence_reference_kind, deterministic_plan_id, deterministic_plan_version,
    deterministic_evidence_span_ids, deterministic_contribution_retained,
    adjudication_state
) ON TABLE public.gold_star_adjudication_jobs TO gold_star_enqueue_owner;
GRANT SELECT (
    job_id, request_id, attempt_ordinal, candidate_set_fingerprint,
    candidate_ids, delivered_answer_provenance, composition_state, adjudication_kind,
    evidence_reference_kind, deterministic_plan_id, deterministic_plan_version,
    deterministic_evidence_span_ids, deterministic_contribution_retained
) ON TABLE public.gold_star_adjudication_jobs TO gold_star_enqueue_owner;
GRANT INSERT (
    event_id, job_id, previous_state, new_state, reason_code, occurred_at
) ON TABLE public.gold_star_adjudication_events TO gold_star_enqueue_owner;
GRANT SELECT (job_id) ON TABLE public.gold_star_adjudication_events
    TO gold_star_enqueue_owner;

CREATE OR REPLACE FUNCTION public.enqueue_gold_star_adjudication_job_v2(
    p_job_id UUID,
    p_request_id CHAR(32),
    p_attempt_ordinal SMALLINT,
    p_candidate_set_fingerprint CHAR(64),
    p_candidate_ids TEXT[],
    p_delivered_answer_provenance TEXT,
    p_composition_state TEXT,
    p_evidence_reference_kind TEXT,
    p_deterministic_plan_id TEXT DEFAULT NULL,
    p_deterministic_plan_version TEXT DEFAULT NULL,
    p_deterministic_evidence_span_ids TEXT[] DEFAULT '{}',
    p_deterministic_contribution_retained TEXT DEFAULT 'not_applicable'
)
RETURNS UUID
LANGUAGE plpgsql
SECURITY DEFINER
SET search_path = pg_catalog
AS $enqueue$
DECLARE
    stored_job_id UUID;
    stored_fingerprint CHAR(64);
    stored_candidate_ids TEXT[];
    stored_provenance TEXT;
    stored_composition_state TEXT;
    stored_evidence_kind TEXT;
    stored_plan_id TEXT;
    stored_plan_version TEXT;
    stored_span_ids TEXT[];
    stored_retention TEXT;
BEGIN
    IF p_job_id IS NULL THEN
        RAISE EXCEPTION 'job_id_required';
    END IF;
    IF p_evidence_reference_kind IS NULL OR p_evidence_reference_kind NOT IN (
        'provider_delivered', 'deterministic_registered'
    ) THEN
        RAISE EXCEPTION 'evidence_reference_not_enqueue_eligible';
    END IF;
    IF p_evidence_reference_kind = 'deterministic_registered'
       AND p_deterministic_contribution_retained <> 'retained' THEN
        RAISE EXCEPTION 'deterministic_evidence_not_retained';
    END IF;

    INSERT INTO public.gold_star_adjudication_jobs (
        job_id, request_id, attempt_ordinal, candidate_set_fingerprint,
        candidate_ids, delivered_answer_provenance, composition_state,
        evidence_reference_kind, deterministic_plan_id, deterministic_plan_version,
        deterministic_evidence_span_ids, deterministic_contribution_retained,
        adjudication_state
    ) VALUES (
        p_job_id, p_request_id, p_attempt_ordinal, p_candidate_set_fingerprint,
        p_candidate_ids, p_delivered_answer_provenance, p_composition_state,
        p_evidence_reference_kind, p_deterministic_plan_id, p_deterministic_plan_version,
        COALESCE(p_deterministic_evidence_span_ids, '{}'),
        p_deterministic_contribution_retained, 'queued'
    )
    ON CONFLICT (request_id, attempt_ordinal, adjudication_kind) DO NOTHING
    RETURNING job_id INTO stored_job_id;

    IF FOUND THEN
        INSERT INTO public.gold_star_adjudication_events (
            event_id, job_id, previous_state, new_state, reason_code, occurred_at
        ) VALUES (
            pg_catalog.gen_random_uuid(), stored_job_id, NULL, 'queued',
            'job_enqueued', pg_catalog.clock_timestamp()
        );
        RETURN stored_job_id;
    END IF;

    SELECT job_id, candidate_set_fingerprint, candidate_ids,
           delivered_answer_provenance, composition_state,
           evidence_reference_kind, deterministic_plan_id,
           deterministic_plan_version, deterministic_evidence_span_ids,
           deterministic_contribution_retained
    INTO stored_job_id, stored_fingerprint, stored_candidate_ids,
         stored_provenance, stored_composition_state, stored_evidence_kind,
         stored_plan_id, stored_plan_version, stored_span_ids, stored_retention
    FROM public.gold_star_adjudication_jobs
    WHERE request_id = p_request_id
      AND attempt_ordinal = p_attempt_ordinal
      AND adjudication_kind = 'gold_star_candidate';

    IF stored_fingerprint IS DISTINCT FROM p_candidate_set_fingerprint
       OR stored_candidate_ids IS DISTINCT FROM p_candidate_ids
       OR stored_provenance IS DISTINCT FROM p_delivered_answer_provenance
       OR stored_composition_state IS DISTINCT FROM p_composition_state
       OR stored_evidence_kind IS DISTINCT FROM p_evidence_reference_kind
       OR stored_plan_id IS DISTINCT FROM p_deterministic_plan_id
       OR stored_plan_version IS DISTINCT FROM p_deterministic_plan_version
       OR stored_span_ids IS DISTINCT FROM COALESCE(p_deterministic_evidence_span_ids, '{}')
       OR stored_retention IS DISTINCT FROM p_deterministic_contribution_retained THEN
        RAISE EXCEPTION 'idempotency_key_payload_conflict';
    END IF;
    RETURN stored_job_id;
END;
$enqueue$;

ALTER FUNCTION public.enqueue_gold_star_adjudication_job_v2(
    UUID, CHAR(32), SMALLINT, CHAR(64), TEXT[], TEXT, TEXT,
    TEXT, TEXT, TEXT, TEXT[], TEXT
) OWNER TO gold_star_enqueue_owner;
REVOKE CREATE ON SCHEMA public FROM gold_star_enqueue_owner;

REVOKE ALL ON FUNCTION public.enqueue_gold_star_adjudication_job_v2(
    UUID, CHAR(32), SMALLINT, CHAR(64), TEXT[], TEXT, TEXT,
    TEXT, TEXT, TEXT, TEXT[], TEXT
) FROM PUBLIC, gold_star_worker;
GRANT EXECUTE ON FUNCTION public.enqueue_gold_star_adjudication_job_v2(
    UUID, CHAR(32), SMALLINT, CHAR(64), TEXT[], TEXT, TEXT,
    TEXT, TEXT, TEXT, TEXT[], TEXT
) TO gold_star_web_enqueue;

-- Worker remains claim/complete only. No web principal gets table access.
REVOKE ALL ON TABLE public.gold_star_adjudication_jobs,
    public.gold_star_adjudication_results,
    public.provider_capacity_reservations,
    public.gold_star_adjudication_events
FROM gold_star_web_enqueue, gold_star_worker;

COMMIT;

           OR span_id = ANY(seen) THEN
            RETURN FALSE;
        END IF;
        seen := pg_catalog.array_append(seen, span_id);
    END LOOP;
    RETURN TRUE;
END;
$validate$;

ALTER TABLE public.gold_star_adjudication_jobs
    DROP CONSTRAINT IF EXISTS gold_star_evidence_reference_contract;
ALTER TABLE public.gold_star_adjudication_jobs
    ADD CONSTRAINT gold_star_evidence_reference_contract CHECK (
        evidence_reference_kind IN ('provider_delivered', 'deterministic_registered', 'unavailable')
        AND deterministic_contribution_retained IN ('retained', 'not_retained', 'not_verified', 'not_applicable')
        AND cardinality(deterministic_evidence_span_ids) <= 16
        AND (
            (
                evidence_reference_kind = 'deterministic_registered'
                AND deterministic_plan_id IS NOT NULL
                AND deterministic_plan_id ~ '^[a-z0-9]+(_[a-z0-9]+)*_v[1-9][0-9]*$'
                AND deterministic_plan_version IS NOT NULL
                AND deterministic_plan_version ~ '^[1-9][0-9]*$'
                AND deterministic_plan_id ~ ('_v' || deterministic_plan_version || '$')
                AND cardinality(deterministic_evidence_span_ids) BETWEEN 1 AND 16
                AND public.gold_star_valid_deterministic_span_ids(
                    deterministic_plan_id, deterministic_evidence_span_ids
                )
                AND deterministic_contribution_retained IN ('retained', 'not_retained', 'not_verified')
            )
            OR
            (
                evidence_reference_kind IN ('provider_delivered', 'unavailable')
                AND deterministic_plan_id IS NULL
                AND deterministic_plan_version IS NULL
                AND cardinality(deterministic_evidence_span_ids) = 0
                AND deterministic_contribution_retained = 'not_applicable'
            )
        )
    );

-- Existing rows without reconstructable references are terminally ineligible;
-- do not let the worker spend provider capacity on evidence that cannot be rebuilt.
WITH ineligible AS (
    UPDATE public.gold_star_adjudication_jobs
    SET adjudication_state = 'not_eligible',
        completed_at = pg_catalog.clock_timestamp(),
        updated_at = pg_catalog.clock_timestamp()
    WHERE evidence_reference_kind = 'unavailable'
      AND adjudication_state = 'queued'
    RETURNING job_id
)
INSERT INTO public.gold_star_adjudication_events (
    event_id, job_id, previous_state, new_state, reason_code, occurred_at
)
SELECT pg_catalog.gen_random_uuid(), job_id, 'queued', 'not_eligible',
       'durable_evidence_unavailable', pg_catalog.clock_timestamp()
FROM ineligible;

-- Replace the v2 claim signature so workers receive the exact persisted evidence package.
DROP FUNCTION public.claim_gold_star_adjudication_jobs_v2(INTEGER, INTEGER);
CREATE FUNCTION public.claim_gold_star_adjudication_jobs_v2(
    p_limit INTEGER DEFAULT 1,
    p_lease_seconds INTEGER DEFAULT 120
)
RETURNS TABLE (
    job_id UUID,
    request_id CHAR(32),
    candidate_ids TEXT[],
    delivered_answer_provenance TEXT,
    composition_state TEXT,
    evidence_reference_kind TEXT,
    deterministic_plan_id TEXT,
    deterministic_plan_version TEXT,
    deterministic_evidence_span_ids TEXT[],
    deterministic_contribution_retained TEXT,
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
          AND j.evidence_reference_kind <> 'unavailable'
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
                  j.evidence_reference_kind, j.deterministic_plan_id,
                  j.deterministic_plan_version, j.deterministic_evidence_span_ids,
                  j.deterministic_contribution_retained,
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
           c.evidence_reference_kind, c.deterministic_plan_id,
           c.deterministic_plan_version, c.deterministic_evidence_span_ids,
           c.deterministic_contribution_retained,
           c.attempt_count, c.lease_expires_at, t.raw_token
    FROM claimed AS c
    JOIN tokenized AS t ON t.job_id = c.job_id
    JOIN logged AS l ON l.job_id = c.job_id;
END;
$claim$;

-- DROP/CREATE resets ownership and ACLs; restore the restricted definer owner explicitly.
GRANT CREATE ON SCHEMA public TO gold_star_ledger_owner;
ALTER FUNCTION public.claim_gold_star_adjudication_jobs_v2(INTEGER, INTEGER)
    OWNER TO gold_star_ledger_owner;
REVOKE CREATE ON SCHEMA public FROM gold_star_ledger_owner;
REVOKE ALL ON FUNCTION public.claim_gold_star_adjudication_jobs_v2(INTEGER, INTEGER)
    FROM PUBLIC;
GRANT EXECUTE ON FUNCTION public.claim_gold_star_adjudication_jobs_v2(INTEGER, INTEGER)
    TO gold_star_worker;

GRANT USAGE ON SCHEMA public TO gold_star_enqueue_owner, gold_star_web_enqueue;
GRANT CREATE ON SCHEMA public TO gold_star_enqueue_owner;
GRANT INSERT (
    job_id, request_id, attempt_ordinal, candidate_set_fingerprint,
    candidate_ids, delivered_answer_provenance, composition_state,
    evidence_reference_kind, deterministic_plan_id, deterministic_plan_version,
    deterministic_evidence_span_ids, deterministic_contribution_retained,
    adjudication_state
) ON TABLE public.gold_star_adjudication_jobs TO gold_star_enqueue_owner;
GRANT SELECT (
    job_id, request_id, attempt_ordinal, candidate_set_fingerprint,
    candidate_ids, delivered_answer_provenance, composition_state, adjudication_kind,
    evidence_reference_kind, deterministic_plan_id, deterministic_plan_version,
    deterministic_evidence_span_ids, deterministic_contribution_retained
) ON TABLE public.gold_star_adjudication_jobs TO gold_star_enqueue_owner;
GRANT INSERT (
    event_id, job_id, previous_state, new_state, reason_code, occurred_at
) ON TABLE public.gold_star_adjudication_events TO gold_star_enqueue_owner;
GRANT SELECT (job_id) ON TABLE public.gold_star_adjudication_events
    TO gold_star_enqueue_owner;

CREATE OR REPLACE FUNCTION public.enqueue_gold_star_adjudication_job_v2(
    p_job_id UUID,
    p_request_id CHAR(32),
    p_attempt_ordinal SMALLINT,
    p_candidate_set_fingerprint CHAR(64),
    p_candidate_ids TEXT[],
    p_delivered_answer_provenance TEXT,
    p_composition_state TEXT,
    p_evidence_reference_kind TEXT,
    p_deterministic_plan_id TEXT DEFAULT NULL,
    p_deterministic_plan_version TEXT DEFAULT NULL,
    p_deterministic_evidence_span_ids TEXT[] DEFAULT '{}',
    p_deterministic_contribution_retained TEXT DEFAULT 'not_applicable'
)
RETURNS UUID
LANGUAGE plpgsql
SECURITY DEFINER
SET search_path = pg_catalog
AS $enqueue$
DECLARE
    stored_job_id UUID;
    stored_fingerprint CHAR(64);
    stored_candidate_ids TEXT[];
    stored_provenance TEXT;
    stored_composition_state TEXT;
    stored_evidence_kind TEXT;
    stored_plan_id TEXT;
    stored_plan_version TEXT;
    stored_span_ids TEXT[];
    stored_retention TEXT;
BEGIN
    IF p_job_id IS NULL THEN
        RAISE EXCEPTION 'job_id_required';
    END IF;
    IF p_evidence_reference_kind IS NULL OR p_evidence_reference_kind NOT IN (
        'provider_delivered', 'deterministic_registered'
    ) THEN
        RAISE EXCEPTION 'evidence_reference_not_enqueue_eligible';
    END IF;
    IF p_evidence_reference_kind = 'deterministic_registered'
       AND p_deterministic_contribution_retained <> 'retained' THEN
        RAISE EXCEPTION 'deterministic_evidence_not_retained';
    END IF;

    INSERT INTO public.gold_star_adjudication_jobs (
        job_id, request_id, attempt_ordinal, candidate_set_fingerprint,
        candidate_ids, delivered_answer_provenance, composition_state,
        evidence_reference_kind, deterministic_plan_id, deterministic_plan_version,
        deterministic_evidence_span_ids, deterministic_contribution_retained,
        adjudication_state
    ) VALUES (
        p_job_id, p_request_id, p_attempt_ordinal, p_candidate_set_fingerprint,
        p_candidate_ids, p_delivered_answer_provenance, p_composition_state,
        p_evidence_reference_kind, p_deterministic_plan_id, p_deterministic_plan_version,
        COALESCE(p_deterministic_evidence_span_ids, '{}'),
        p_deterministic_contribution_retained, 'queued'
    )
    ON CONFLICT (request_id, attempt_ordinal, adjudication_kind) DO NOTHING
    RETURNING job_id INTO stored_job_id;

    IF FOUND THEN
        INSERT INTO public.gold_star_adjudication_events (
            event_id, job_id, previous_state, new_state, reason_code, occurred_at
        ) VALUES (
            pg_catalog.gen_random_uuid(), stored_job_id, NULL, 'queued',
            'job_enqueued', pg_catalog.clock_timestamp()
        );
        RETURN stored_job_id;
    END IF;

    SELECT job_id, candidate_set_fingerprint, candidate_ids,
           delivered_answer_provenance, composition_state,
           evidence_reference_kind, deterministic_plan_id,
           deterministic_plan_version, deterministic_evidence_span_ids,
           deterministic_contribution_retained
    INTO stored_job_id, stored_fingerprint, stored_candidate_ids,
         stored_provenance, stored_composition_state, stored_evidence_kind,
         stored_plan_id, stored_plan_version, stored_span_ids, stored_retention
    FROM public.gold_star_adjudication_jobs
    WHERE request_id = p_request_id
      AND attempt_ordinal = p_attempt_ordinal
      AND adjudication_kind = 'gold_star_candidate';

    IF stored_fingerprint IS DISTINCT FROM p_candidate_set_fingerprint
       OR stored_candidate_ids IS DISTINCT FROM p_candidate_ids
       OR stored_provenance IS DISTINCT FROM p_delivered_answer_provenance
       OR stored_composition_state IS DISTINCT FROM p_composition_state
       OR stored_evidence_kind IS DISTINCT FROM p_evidence_reference_kind
       OR stored_plan_id IS DISTINCT FROM p_deterministic_plan_id
       OR stored_plan_version IS DISTINCT FROM p_deterministic_plan_version
       OR stored_span_ids IS DISTINCT FROM COALESCE(p_deterministic_evidence_span_ids, '{}')
       OR stored_retention IS DISTINCT FROM p_deterministic_contribution_retained THEN
        RAISE EXCEPTION 'idempotency_key_payload_conflict';
    END IF;
    RETURN stored_job_id;
END;
$enqueue$;

ALTER FUNCTION public.enqueue_gold_star_adjudication_job_v2(
    UUID, CHAR(32), SMALLINT, CHAR(64), TEXT[], TEXT, TEXT,
    TEXT, TEXT, TEXT, TEXT[], TEXT
) OWNER TO gold_star_enqueue_owner;
REVOKE CREATE ON SCHEMA public FROM gold_star_enqueue_owner;

REVOKE ALL ON FUNCTION public.enqueue_gold_star_adjudication_job_v2(
    UUID, CHAR(32), SMALLINT, CHAR(64), TEXT[], TEXT, TEXT,
    TEXT, TEXT, TEXT, TEXT[], TEXT
) FROM PUBLIC, gold_star_worker;
GRANT EXECUTE ON FUNCTION public.enqueue_gold_star_adjudication_job_v2(
    UUID, CHAR(32), SMALLINT, CHAR(64), TEXT[], TEXT, TEXT,
    TEXT, TEXT, TEXT, TEXT[], TEXT
) TO gold_star_web_enqueue;

-- Worker remains claim/complete only. No web principal gets table access.
REVOKE ALL ON TABLE public.gold_star_adjudication_jobs,
    public.gold_star_adjudication_results,
    public.provider_capacity_reservations,
    public.gold_star_adjudication_events
FROM gold_star_web_enqueue, gold_star_worker;

COMMIT;
