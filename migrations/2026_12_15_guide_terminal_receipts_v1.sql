-- Migration: guide request terminal receipts v1
-- Apply once using deployment/migration credentials before enabling
-- GUIDE_TERMINAL_RECEIPT_DATABASE_URL for the least-privilege runtime role.
CREATE TABLE IF NOT EXISTS guide_request_terminal_receipts (
    request_id TEXT PRIMARY KEY,
    receipt_version INTEGER NOT NULL,
    body_read_outcome TEXT NOT NULL,
    http_status INTEGER,
    response_completed BOOLEAN NOT NULL,
    terminal_disposition TEXT NOT NULL,
    classification_evidence_state TEXT NOT NULL,
    counter_evidence_state TEXT NOT NULL,
    composition_attempt_count INTEGER NOT NULL,
    provider_route_count INTEGER NOT NULL,
    provider_attempt_count INTEGER NOT NULL,
    provider_success_count INTEGER NOT NULL,
    provider_failure_count INTEGER NOT NULL,
    provider_admission_denied_count INTEGER NOT NULL,
    provider_terminal_state TEXT NOT NULL,
    response_sha256 TEXT,
    receipt_state TEXT NOT NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);

-- Runtime access is intentionally restricted to the application DML role.
-- Grant SELECT/INSERT only after substituting the actual deployment role name:
-- GRANT SELECT, INSERT ON guide_request_terminal_receipts TO <runtime_role>;
