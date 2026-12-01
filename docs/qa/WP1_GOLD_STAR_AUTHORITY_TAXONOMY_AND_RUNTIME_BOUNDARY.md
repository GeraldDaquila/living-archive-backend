# WP1 — Gold Star authority taxonomy and runtime boundary

**Priority:** P0 — first implementation package  
**Status:** Ready for implementation  
**Objective:** Ensure only the right kind of Gold Star evidence can influence the right kind of visitor query, while preserving all historical and approved evidence.

## 1. Visitor outcome

A visitor receives an answer shaped only by relevant, explicitly authorized intelligence. Exact approved answers remain exact-query bounded. Structural lessons transfer only within reviewed qualifying contexts and abstention boundaries. Response-quality exemplars calibrate quality without leaking their content into unrelated answers. Near-misses, diagnostics, pending candidates and historical-only records cannot influence live composition.

## 2. Existing implementation to preserve

Initial source inspection found:
- `gold_star_inventory.py` derives inventory from canonical registry records rather than fixed totals and separately reports approved, runtime-transfer, exact-only, superseded, exemplar, pending and diagnostic counts.
- `gold_star_lessons.py` requires approved status, explicit boolean `runtime_transfer`, and reconciled qualitative transfer reviews; it excludes answer text, facts, examples, citations and doorways from cross-question transfer.
- `gold_star_semantic_retrieval.py` embeds approved lesson metadata, reuses the shared embedding model, caches vectors, and keeps warmup opt-in.
- `docs/qa/gold_star_qualitative_transfer_review.json` defines reasoning family, transferable discipline, qualifying context, abstention boundary and activation.
- `docs/qa/gold_star_transferability_map.json` explicitly describes itself as observational and not an authorization for visitor-facing reuse.
- The v2 adaptive intelligence standard preserves exact-query authority and prohibits inferred transfer permission.

This WP is a reconciliation and contract-strengthening exercise, not permission to redesign or duplicate these systems.

## 3. Required authority classes

| Class | Live influence | Evaluation / historical role |
|---|---|---|
| Approved structural lesson with explicit transfer approval and valid review | Conditional, within qualifying context and abstention boundary | Held-out transfer and regression |
| Exact-query authority | Exact match only; never generalized | Exact benchmark and regression |
| Approved response-quality exemplar | No general lesson transfer; may be used only through an explicitly governed quality-evaluation mechanism | Calibration and blind quality evaluation |
| Superseded historical reference | None | Historical audit and successor lineage |
| Pending approval candidate | None | Candidate review only |
| Near-miss / diagnostic / regression fixture | None in composition | Negative controls and regression tests |
| Numbering/display metadata | None | Editorial inventory only |

A record's approval status alone does not imply general runtime transfer. Subsystem names, display serials, registry position, semantic similarity, provider preference or historical presence cannot grant authority.

## 4. Implementation tasks

1. Read the full canonical registry schema and all runtime consumers; identify every path by which records or lessons can enter visitor composition, deterministic recovery, provider prompts, evaluation, or telemetry.
2. Derive a current inventory snapshot from canonical files. Reconcile approved status, explicit transfer flags, qualitative reviews, exact-only records, exemplars, superseded records, pending candidates, diagnostics, transfer-map entries and duplicate/missing IDs.
3. Confirm that the transferability map remains observational and cannot authorize runtime transfer.
4. Confirm exact-query answer lookup is independent from general lesson retrieval and cannot widen through semantic similarity.
5. Confirm exemplars cannot enter the structural lesson source or provider composition as answer text.
6. Confirm pending, historical-only, superseded, near-miss and diagnostic records are excluded from all live learning/composition paths while remaining available to tests and audits.
7. Confirm only explicit approved transfer records with complete review metadata can enter lesson retrieval; validate subject identity, qualifying context and abstention boundary.
8. Add or refine focused tests for each allow/deny boundary and for registry reconciliation. Preserve existing benchmark IDs, frozen responses and negative fixtures.
9. Add a machine-readable audit report or test artifact that derives counts and ID sets from canonical source files; never hard-code totals.
10. Document any existing exception or ambiguity; do not silently reinterpret legacy approvals or modify an individual Gold Star's authority without explicit approval.

## 5. Required test matrix

- Approved + runtime transfer + complete review → eligible for conditional structural retrieval.
- Approved + runtime transfer false → not eligible for general structural retrieval.
- Approved response-quality exemplar → excluded from structural lesson source.
- Exact-query authority → available only under exact-query contract.
- Superseded approved record → historical only, not active lesson.
- Pending approval → excluded from live composition.
- Near-miss / diagnostic → excluded from live composition; retained as negative control.
- Transfer-map entry without explicit registry approval → cannot authorize retrieval.
- Semantic similarity without qualifying context → abstain / no transfer.
- Missing or duplicate review / benchmark IDs → fail closed.
- Missing abstention boundary or reasoning family → fail closed.
- Display number / subsystem label changes → cannot change authority.
- No exemplar answer, factual claim, example, citation or doorway leakage across questions.

## 6. Acceptance gates

- Canonical inventory and set reconciliation pass using derived counts.
- No approved record is rewritten, renumbered, deleted, downgraded or newly authorized by this WP.
- Every live lesson has explicit approval, explicit transfer permission and a complete qualitative review.
- Exact-query, exemplar, historical, pending and diagnostic boundaries pass both positive and negative tests.
- All current Gold Star registry, lesson, semantic retrieval, transferability, runtime authority, deterministic recovery and relevant visitor-path tests pass.
- No new synchronous provider call or unbounded retrieval work is introduced.
- PR evidence includes changed-file review, test output, derived inventory report and exact commit.
- Primary/mirror production promotion remains a later release gate; this WP does not authorize it automatically.

## 7. Out of scope

- Rewriting Gold Star records or their approved answers.
- Re-ranking providers or changing provider credentials.
- Expanding the live lesson count or relaxing transfer thresholds.
- Building the effectiveness ledger (WP4).
- Changing embedding models or enabling warmup by default.
- Changing protected production `main.py` directly.
- Deploying to production before all tests and approval gates pass.

## 8. Completion evidence

Record:
- Base and resulting commit SHAs.
- Derived inventory and reconciliation output.
- Test commands and pass/fail results.
- Allow/deny matrix results.
- Any exceptions requiring user decision.
- PR review and merge state.
- Deployment and live visitor evidence only if separately authorized and actually verified.
