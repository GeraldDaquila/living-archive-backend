# Owner-Controlled Two-Stage Gold Star Process

**Authority:** Gerald Daquila is the sole final adjudicator for Gold Star elevation.
**Change control:** This process is fixed. It must not be reordered, expanded, shortened, reinterpreted, or replaced without Gerald's explicit approval.

## Stage 1 — engineering completion and owner retest

The purpose of Stage 1 is to put a structurally corrected, tested code change in front of the owner for a real visitor-facing retest.

1. Diagnose and structurally repair the defect in code, or update the existing implementation where appropriate.
2. Preserve the original near-miss examples and regression fixtures unless the owner explicitly authorizes a change.
3. Run relevant tests, CI, and pre-merge preflight.
4. Merge the corrected code to `main`. **Stage 1 merge must not depend on Stage 2 approval, Gold Star admission, or a post-merge production visitor-acceptance result.**
5. Verify deployment of the exact merge commit to Gerald's Workspace (primary) and USE2-Mirror (mirror).
6. Confirm the live visitor path is serving the exact deployed commit and make the revised answer available for the owner's retest.
7. Stop at owner retest. The candidate remains a candidate/near-miss; no Gold Star elevation is implied.

If a pre-merge check fails, resolve it and repeat the preflight. If a deployment fails or serves the wrong commit, resolve that deployment issue and repeat verification. Do not substitute a Stage 2 gate for a Stage 1 task.

## Stage 2 — Gold Star elevation

Stage 2 begins **only after Gerald explicitly approves the Stage 1 visitor-facing result and directs Gold Star elevation** (for example, “elevate to Gold Star”).

1. Bind the approval to the exact commit and visitor-facing evidence Gerald reviewed.
2. Run Gold Star registry/admission validation, exact-query and paraphrase-boundary checks, independent quality review, runtime authority checks, and required primary/mirror verification.
3. Register/elevate only after every required Stage 2 gate passes.
4. If a gate fails, keep the candidate unelevated, repair the defect, and report the evidence. Do not infer approval from a successful test, merge, deployment, or silence.

## Non-negotiable invariants

- Gerald is the sole final Gold Star adjudicator. Never ask who the adjudicator is.
- Stage 1 is: **fix → validate/preflight → merge → deploy → verify → owner retest**.
- Stage 2 is: **explicit owner approval → Gold Star admission/elevation gates → verified elevation**.
- Never hold Stage 1 hostage to Stage 2.
- Never start Stage 2 from a push, green CI, deployment, assistant recommendation, or inferred consent.
- Never claim code is live or retestable until the exact commit is verified on both named services and the visitor path is confirmed.
- Preserve already-approved Gold Stars, exact-answer authority, deterministic fallback, and near-miss exemplars unless Gerald explicitly authorizes a change.
- Do not change this process without Gerald's explicit approval.

## Executable enforcement

`scripts/owner_controlled_process_contract.py` defines the allowed state transitions and fail-closed evidence requirements. `tests/test_owner_controlled_process_contract.py` locks the ordering, Stage 1 independence, and explicit Stage 2 owner-approval boundary. These tests are part of the Gold Star Elevation Orchestrator preflight.
