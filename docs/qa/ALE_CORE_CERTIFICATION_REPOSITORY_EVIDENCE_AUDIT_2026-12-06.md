# ALE Core Certification — Repository Evidence Audit

**Audit date:** 2026-12-06  
**Audited revision:** `17e60704ba8bc26ece1a119c88ec25f62babd204` (main)  
**Scope:** Repository architecture, contracts, tests, and existing capture evidence; not a full local test run or a live visitor quality study.  
**Disposition:** Core architecture is materially implemented; formal certification remains **NOT YET VERIFIED** pending an integrated test/evidence package and current live-path verification. Optional LLM causal validation remains a separate claim.

## Findings by control

### A. Gold Star governance and integrity — strong code/test evidence

- `gold_star_lessons.py` restricts loaded learning records to explicitly approved status and validates unique benchmark identities and qualitative transfer review integrity.
- `tests/test_gold_star_lessons.py` covers approved-only loading, exact-query behavior, active transfer records, unrelated-question abstention, and reconstructed-record exclusion.
- `tests/test_gold_star_runtime_authority_boundary.py` checks exact-answer authority separately from structural guidance and ensures a cross-question answer leak is rejected.
- Recent main commit `c14e5ea476ea9597d414f70e9c0eb2db10ee7b49` describes a newly approved measurement exemplar as immutable standalone feedback—not runtime transfer, exact-answer authority, deterministic fallback, or active learning contribution.

**Assessment:** governance boundaries are implemented and tested in representative contracts. This does not mean every registry record or current visitor selection has been freshly audited in this document.

### B. Semantic retrieval and selective transfer — implementation and targeted tests present

- `gold_star_semantic_retrieval.py` embeds approved runtime-transfer lesson metadata; exemplar answers are not embedded. The index filters to records with explicit `runtime_transfer`.
- `tests/test_gold_star_semantic_integration.py` uses real BGE embeddings and tests a held-out paraphrase against a near-domain distractor.
- Selector equivalence and precomputed-index workflows exist and test ranking/scale behavior.

**Assessment:** evidence of a governed retrieval capability and targeted relevance tests. The tested paraphrase/distractor pair is not a representative visitor cohort or a semantic certification of broad generalization.

### C. Deterministic learning application and provider independence — real code path present

- `gold_star_deterministic_composition.py` renders only closed, registered structural plans, requires explicit authority mode and reviewed discipline/boundary terms, and fails closed on unknown/incompatible plans.
- `tests/test_gold_star_deterministic_composition.py` covers plan application, refusal of unknown/incompatible plans, main-path consumption, request trace attribution, and provider-exhaustion survival.
- `deterministic_answer_recovery.py` provides bounded provider-independent recovery; dedicated tests protect reflective/conceptual response behavior.
- The repo has separate exact-answer, structural-transfer, deterministic-recovery, and provider-composition boundaries.

**Assessment:** provider independence is architecturally credible and has targeted tests. A current end-to-end pass across all visitor routes, under provider outage, was not executed as part of this audit.

### D. Attribution and observability — request-level contracts exist

- `gold_star_adjudication_trace.py` and related tests distinguish selection, application, final delivery, and outcome evaluation.
- `tests/test_gold_star_final_delivery_attribution.py` explicitly asserts that provider delivery alone is not application or quality certification; deterministic replacement remains separately attributed.
- `tests/test_gold_star_request_disposition.py` checks content-free request disposition, explicit seam classification, and non-attribution of unknown routes.

**Assessment:** useful attribution framework is present. Traces do not themselves prove answer quality; runtime trace completeness and visitor-path coverage need an evidence run.

### E. Quality validation — material limitation remains

- `docs/qa/GOLD_STAR_V2_FIRST_RESPONSE_QUALITY_FLOOR.md` states the goal of source-independent first-response quality across LLM, exact, deterministic/recovery, and specialist routes.
- That same charter identifies known gaps: integrity checks are not intellectual quality; semantic shadow heuristics do not certify meaning; task classification is shallow; paired real-output path evidence is missing/narrow; deterministic capability boundaries and broad representative evaluation need continued verification.
- `docs/qa/ADAPTIVE_IMPROVEMENT_ACCEPTANCE_PROTOCOL.md` correctly requires higher-level evidence for attributable application, comparative improvement, and durable visitor effect.

**Assessment:** this is the critical limit on formal Core Certification. Strong governance and fallback tests cannot be promoted to a blanket claim of Gold Star-level quality on every path. Certification must be bounded to the controls actually evidenced.

## Current matched-pair workflow evidence

PR #2617 triggered workflow run **47603759586**. Its **matched-pair-contract** job completed successfully. It checked out the candidate revision, installed the test transport, verified the pinned held-out set, and ran the matched-pair harness contract tests. The provider-capture job was **skipped**, as expected for a pull request; no live provider calls or quota expenditure occurred.

This CI pass validates harness structure and safety gates. It is not a captured matched-pair evaluation and does not establish an LLM effect.

The exact main commit `17e60704ba8bc26ece1a119c88ec25f62babd204` has three completed successful Actions runs: paired capture `47598782053`, provider health regression `47598782012`, and v487 production validation `47598781997`. These are green workflow outcomes for those named checks, not a full ALE core certification test matrix.\n\nThe paired capture (run 47598782053, artifact 15966088463, as summarized in the project evidence) showed runtime/provenance distinctions and deterministic fallbacks; it was not a multi-case blind treatment/control batch. The capture's parity fields are operational diagnostics, not blind answer-quality scores.

## Certification decision

| Track / claim | Decision | Reason |
|---|---|---|
| Governed Gold Star registry and transfer boundaries | **Implemented; targeted tests exist** | Approval, authority, abstention, and leakage contracts are present |
| Deterministic structural application | **Implemented; targeted tests exist** | Closed plans, fail-closed boundaries, and request attribution are tested |
| Provider-independent fallback architecture | **Strong evidence; integrated outage certification pending** | Deterministic recovery exists, but this audit did not execute a full live route/outage matrix |
| ALE Core Certification as a visitor-facing quality architecture | **NOT YET VERIFIED** | Need current integrated test evidence, live-path trace coverage, and bounded representative quality sampling |
| LLM causal enhancement | **NOT YET VERIFIED / separate optional track** | No valid blinded matched treatment/control score set in this audit |
| Durable visitor improvement | **NOT YET VERIFIED** | No prospective/unseen visitor cohort with attributable outcomes |

## Smallest next certification actions

1. Run the focused, non-provider test collection on the exact current main SHA: Gold Star lesson/registry integrity, semantic selector integration/equivalence, deterministic composition/recovery, request disposition, final delivery attribution, and visitor boundary contracts.
2. Review latest main CI results for these same suites and report exact run/commit references; do not infer current test status from older green runs.
3. Produce a small representative visitor-path evidence set with explicit route/provenance labels across exact Gold Star, structural-learning + LLM, deterministic learning composition, generic deterministic recovery, and provider success/failure/fallback. Include negative/abstention cases and no answer-content telemetry.
4. Blind-review the response samples against the existing eight-dimension standard. State sample limits; do not call this causal ALE improvement.
5. Certify only the subcontrols that pass. Keep matched-pair LLM validation optional and separate; provider exhaustion cannot invalidate an otherwise passing core resilience control.

No runtime code, provider credentials, quotas, or Render deployment was changed by this audit.
