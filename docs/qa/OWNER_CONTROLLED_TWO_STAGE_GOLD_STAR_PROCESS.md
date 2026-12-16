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
2. Run automated admission checks: registry integrity, exact-question/family boundaries, provenance and response-hash integrity, rubric thresholds, and runtime-authority boundaries. These checks validate evidence and invariants; they do not create another decision-maker.
3. The quality assessment is prepared against the published rubric and the exact frozen response. Gerald's explicit Stage 2 instruction is the sole final quality adjudication and approval. No separate independent reviewer, reviewer sign-off, or second human approval is required.
4. Register/elevate only after the owner's approval and all applicable automated integrity/runtime gates pass.
5. If an automated gate fails, repair the underlying evidence or implementation defect and rerun it. Do not create a new approval layer or require an unavailable independent reviewer.

## Non-negotiable invariants

- Gerald is the sole final Gold Star adjudicator. Never ask who the adjudicator is.
- Stage 1 is: **fix → validate/preflight → merge → deploy → verify → owner retest**.
- Stage 2 is: **explicit owner approval → automated evidence/admission checks → verified elevation**.
- Never hold Stage 1 hostage to Stage 2.
- Never start Stage 2 from a push, green CI, deployment, assistant recommendation, or inferred consent.
- Never claim code is live or retestable until the exact commit is verified on both named services and the visitor path is confirmed.
- Preserve already-approved Gold Stars, exact-answer authority, deterministic fallback, and near-miss exemplars unless Gerald explicitly authorizes a change.
- Do not change this process without Gerald's explicit approval.

## Executable enforcement

`scripts/owner_controlled_process_contract.py` defines the allowed state transitions and fail-closed evidence requirements. `tests/test_owner_controlled_process_contract.py` locks the ordering, Stage 1 independence, owner-only final adjudication, and automated admission/runtime boundaries. At runtime, exact-answer loading and semantic Gold Star retrieval both consume `gold_star_quality_admission.gold_star_quality_admitted`; v3 admissions additionally require the artifact-bound Stage 2 packet to validate, match the canonical question and frozen response hashes, and contain Gerald’s explicit `ELEVATE_TO_GOLD_STAR` decision. Missing, mismatched, or held Stage 2 evidence is not served as Gold Star authority. Stage 1 code-only merges remain independent of this Stage 2 packet. These tests are part of the Gold Star Elevation Orchestrator preflight.
