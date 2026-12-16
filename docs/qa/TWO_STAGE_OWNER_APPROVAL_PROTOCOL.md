# Two-Stage Owner Approval Protocol

**Governing process:** `docs/qa/OWNER_CONTROLLED_TWO_STAGE_GOLD_STAR_PROCESS.md`  
**Owner and sole final Gold Star adjudicator:** Gerald Daquila  
**Change control:** This protocol is fixed and may not be changed without Gerald's explicit approval.

This document is retained as the canonical protocol entry point. The owner-controlled process document above governs the exact sequence. The Stage 1 / Stage 2 names below refer to that workflow and must not be reinterpreted.

## Stage 1 — engineering completion and owner retest

**Structural repair → tests/CI/preflight → merge to main → verify exact deployment → owner retest.**

- Repair the defect in code or update the existing implementation.
- Preserve the original near-miss exemplars and regression fixtures.
- Run relevant validation, CI, and pre-merge preflight.
- Merge to `main` when Stage 1 pre-merge requirements pass.
- Do not require Stage 2 approval, Gold Star registry admission, or post-merge production acceptance before the Stage 1 merge.
- Verify the exact merge commit is live on Gerald's Workspace primary and USE2-Mirror.
- Verify the visitor path and present the corrected result for Gerald's retest.
- A merge, deployment, successful smoke test, or assistant assessment is not Gold Star approval.

Stage 1 does not grant Gold Star number, general exact-answer authority, active quality contribution, deterministic-fallback eligibility, or adaptive transfer. Preserve the candidate's declared authority limits.

## Stage 2 — explicit Gold Star elevation

Stage 2 starts only after Gerald has reviewed the actual Stage 1 visitor-facing result and explicitly directs elevation (for example, “elevate to Gold Star”).

The approval is bound to the exact retested commit and visitor evidence. Automated admission checks validate registry integrity, response/question hashes, published rubric thresholds, provenance, question-family boundaries, and runtime-authority limits. Gerald's explicit Stage 2 instruction is the sole final quality adjudication and owner approval. There is no independent-review role, second reviewer sign-off, or additional human approval gate.

If an automated check identifies a concrete evidence or implementation defect, repair that defect and rerun the check. Do not turn a missing reviewer into a blocker or add a circular approval dependency.

## Executable enforcement

`scripts/owner_controlled_process_contract.py` and `tests/test_owner_controlled_process_contract.py` encode and test the state ordering, Stage 1 independence, exact-deployment binding, explicit Stage 2 owner approval, and automated evidence/runtime boundaries. The Gold Star Elevation Orchestrator runs these tests during preflight.

The artifact-bound approval packet validator (`scripts/validate_two_stage_approval.py`) remains an evidence validator for registry transitions. Its internal packet field names are schema labels, not permission to insert a new approval checkpoint into Stage 1 or to change the owner-controlled process above. It must never be used to block a Stage 1 code merge that is ready for owner retest.

## Non-negotiable rules

1. Gerald is the sole final adjudicator. Never ask who the adjudicator is.
2. Never hold Stage 1 hostage to Stage 2.
3. Never start Stage 2 without Gerald's explicit approval after owner retest.
4. Never skip the exact-deployment verification before calling a result retestable.
5. Never elevate a candidate because CI is green, a PR is merged, a deployment is live, or the assistant recommends it; only Gerald's explicit Stage 2 instruction authorizes elevation.
6. Preserve approved Gold Stars, canonical exact-answer authority, deterministic fallback, and near-miss exemplars unless Gerald explicitly authorizes a change.
7. Do not alter this process without Gerald's explicit approval.
