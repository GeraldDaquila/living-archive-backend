# Gold Star Elevation Standard Operating Process (SOP)

**Status:** Governing workflow; orchestrator v1 added in `.github/workflows/gold-star-elevation-orchestrator.yml`  
**Version:** 1.0  
**Purpose:** Scale the canonical Gold Star databank toward 600 approved responses without recurring session resets, bulky audits, registry drift, or avoidable production pauses.

## Governing architecture
Gold Star databank + deterministic fallback = reliable floor; LLM providers = optional ceiling. Gold Star elevation is the primary durable capability-growth path. Provider discovery or drafting does not itself confer Gold Star authority.

## Operating principle
**One answer, one approval decision, one canonical record, automated validation, durable checkpoint.** Review new candidate content for substance and approval. Automate schema, uniqueness, numbering, authority, provenance completeness, exact-answer integrity, and regression checks. Do not manually re-audit the whole databank per batch unless an automated integrity check detects a specific registry-wide defect.

## Standard workflow

### 0. Start from the continuity checkpoint
Before a new session or batch, read this SOP, canonical registry/schema, latest merged commit and registry revision, latest batch checkpoint and next identifier/serial, latest passing validation/E2E run, and any open actionable integrity defects. Repository state is authority, not chat memory. Never infer serials, approval state, or batch position from chat alone.

### 1. Candidate capture (draft, not authority)
Capture stable benchmark ID, exact query wording, proposed canonical answer, theme/reasoning family where useful, candidate source/provenance, intended capabilities, and variants/transfer boundary where appropriate. Candidates remain clearly unapproved and must not be served as canonical answer authority.

### 2. Lightweight quality review
Review once against: directness, substance, coherence, grounding/epistemic discipline, stewardship quality where relevant, safety/boundary fit, distinct value versus existing answers, and visitor readiness. Numeric rating is a concise signal, not approval. Recommended minimum 9.0/10 with no critical rubric failure. Below threshold: revise, defer, or reject.

### 2.1 Visitor-quality floor authority (2026-12-08)

Every newly user-approved Gold Star that preserves a reviewed exact query and response is a visitor-facing answer-floor asset by default. Grant exact normalized-query serving for that answer and verify canonical replay at the visitor boundary. Deterministic fallback is a separate system-level floor and must remain available for unmatched or provider-failed queries; do not conflate its route eligibility with per-record exact-answer authority. Exemplar-only status without exact serving is an explicit exception requiring a clear, query-specific reason; it must not be inferred from classification complexity or missing runtime-transfer flags.

Exact-query authority does not grant cross-question learning. Structural lesson contribution, semantic retrieval, doorway authority, and provider/model provenance remain separate optional capabilities, each requiring its own evidence and approval. Visitor outcome is the acceptance criterion: exact approved answer where matched, a useful deterministic floor where unmatched or provider-failed, and LLM output only as validated enhancement above that floor.

### 3. Explicit approval and freeze
Promotion requires explicit steward/user approval of the exact proposed answer or a documented delegated policy. Record approval state/evidence, approver, date, exact reviewed response/source, rating and brief rationale, freeze policy, and limitations. Do not silently edit frozen text. Substantive changes require new review/approval or explicit supersession. Metadata-only corrections require an audit note.

### 4. Registry insertion
The canonical registry is the single authority. Add approved records consistently, preserve existing schema/naming conventions, and never silently rewrite unrelated records. Required minimum: stable benchmark ID, approved status, subsystem, canonical query, exact response, rating, approval evidence/date, reviewed-response/provenance marker, immutable freeze policy, capability flags, theme/reasoning family or transferable lesson when supported, and numbering status/serial if applicable. Optional doorway, variants, assertions, and transfer boundary must be verified; never invent missing evidence.

### 5. Automated pre-commit validation
Check JSON/schema; required fields/statuses; unique IDs and queries as applicable; duplicate/near-duplicate candidates; exact-answer immutability; approval/provenance completeness; numbering consistency; status/capability contradictions; doorway/URL authority; counts/statistics; changed-record inventory/diff size; and relevant safety, routing, fallback, and Gold Star regression tests. Fail with record/field-specific remediation rather than vague global audit blocks.

### 6. Batch and merge policy
Use bounded batches, recommended 10–25 candidates. Draft/review can proceed continuously; only approved records enter canonical registry. Validate changed batch plus registry-wide integrity automatically. Isolate a failing candidate instead of blocking clean records unless the defect is systemic. Never bypass failed required checks or merge without evidence. Avoid broad manual audits between clean batches.

### 7. Post-merge checkpoint and continuity
After each merge, update a machine-readable checkpoint with SOP version, merged SHA, registry path/revision/hash if available, approved count and delta, added IDs/serials, deferred/rejected IDs and brief reasons, next identifier rule, validator/E2E run links and conclusions, known defects, and next bounded task. Next session resumes from this checkpoint without re-counting or re-deciding approved candidates.

### 8. Acceptance requirements
A batch is accepted only when canonical answer text is preserved; registry/metadata validate; new records are unique and correctly assigned; existing approved records remain unchanged except documented corrections; exact-match serving, related-query transfer, and unrelated-query separation behave as specified; deterministic floor remains usable with provider outage/rejection; primary/mirror agree where deployed; and required CI/E2E pass with links in checkpoint. Registry validation alone does not prove live runtime behavior.

## Roles and boundaries
Candidate generator proposes but cannot confer authority. Reviewer/steward approves exact answer. Registry validator enforces schema, uniqueness, authority, numbering, provenance, and integrity. Runtime/E2E proves serving, fallback, transfer, isolation, and parity. Release owner merges only with approval and green evidence. One operator may perform multiple roles, but decision boundaries and evidence remain explicit.

## Defect handling
Pause elevation only for systemic registry defects. Otherwise isolate the affected candidate, make a bounded correction, validate, preserve last-known-good registry/checkpoint, and resume unaffected work. Never conceal systemic authority, safety, or integrity failures.

## Target scale: 600
Grow from 200+ to 600 through incremental batches. Main must remain deployable and internally consistent at every step. Count approved, validated, production-usable records—not drafts, duplicates, or unverified provider outputs.

## Continuity rule
This SOP is a durable anchor across chats and sessions. Resume from repository checkpoint and current main state. Chat summaries are not authority for counts, approvals, serials, or latest test status.

**Short form:** Capture → Review once → Explicit approval → Freeze → Insert → Automated integrity/QA → E2E → Merge → Checkpoint → Continue.


## One-command execution contract (Orchestrator v1)

The Gold Star Elevation Orchestrator consolidates the routine preflight and post-merge live acceptance into a single GitHub Actions workflow. It runs on relevant Gold Star pull requests, relevant pushes to main, or manual `workflow_dispatch`. Manual dispatch accepts a candidate benchmark ID for traceability and can opt into production live E2E.

Required preflight steps:
1. Canonical registry validator.
2. Runtime authority validator.
3. Focused Gold Star registry, authority, question-family, lessons, transfer, adaptive intelligence, and large-registry regression tests.
4. A downloadable run artifact recording candidate/ref/commit and gate outcome.

On main push, the workflow then runs live primary/mirror visitor-query acceptance using the existing smoke test, covering exact, related, and unrelated queries/parity. A failed preflight blocks the production E2E job; a failed required PR check blocks merge under the repository's normal branch protection/merge policy.

**Operator contract:** A user instruction such as “Elevate the Gold Star” authorizes the operator to carry out candidate capture, review against the approved exact answer, repair actionable defects, create/update the PR, monitor required checks, merge only when green, and verify deployment and live E2E. Do not stop after one subtask or ask the user to repeat the workflow. Ask only for a missing substantive answer approval or a permission/safety decision that cannot be inferred. Never bypass a failed gate or claim LIVE before post-merge deployment and visitor-query evidence pass.

**Automation boundary:** v1 automates consolidated validation and post-merge live acceptance; it does not autonomously invent/approve answer content, perform code repair from CI logs, or merge a PR without the operator verifying all required checks. The operator owns those steps and continues them without user babysitting.