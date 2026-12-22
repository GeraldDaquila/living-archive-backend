# CCP-001 — R2 Groq SDK Retry Honesty

**Status:** Process initiated; proposal record only.  
**Steward authorization:** Explicit authorization to initiate the separate constitutional change process received 2026-12-22.  
**Issue:** #2962  
**Baseline:** `main` at `ae3df67b62ef1af720a9bbb9f985cc9bf26b7023`  
**Protected core baseline blob:** `bdc2ce434b4335dad3537f639dde478c29f7fc32`  
**Prior isolated R2 candidate:** `5b1285ab8630635a85313033d67e321588d96abe`

## 1. Purpose

Address the Groq SDK automatic-retry behavior that can create provider attempts outside Provider Bank's candidate-attempt accounting, while preserving the constitutional protection and exact-source integrity of `use_core.py`.

## 2. Bounded proposed change

- Configure the shared Groq SDK client with `max_retries=0`.
- Add metadata-only invocation receipts to protected-core Groq model discovery, primary generation, and recovery generation.
- Preserve the existing deterministic behavior and do not capture prompts, generated text, response bodies, or credentials.
- Synchronize canonical payload identity and exact Git blob pins without disabling or weakening checks.
- Correct the stale exact-core SHA assertion in deterministic safety QA, preserving the assertion's integrity purpose.

## 3. Existing evidence

The prior R2 candidate at `5b1285ab8630635a85313033d67e321588d96abe` passed:
- Python compilation.
- R2 focused tests: 6/6.
- R1 transport regressions: 9/9.
- Protected visitor/provider regressions: 237/237.

The PR-wide System Invariant Lock rejected the ordinary PR because the protected core changed. The deterministic safety QA independently identified an outdated protected-core SHA assertion. Neither failure is to be bypassed.

## 4. Constitutional process

Per `SYSTEM_INVARIANT_LOCK.md`:
1. Confirm the owning component and authoritative baseline.
2. Make the smallest structural change on a branch based on current `main`.
3. Add/retain regression coverage for the defect and adjacent invariants.
4. Exercise the real consumer boundary where applicable.
5. Review the exact candidate commit and all relevant CI results.
6. Obtain explicit steward approval of the exact candidate.
7. Merge/deploy only after release gates and separate deployment authorization.
8. Verify deployed source identity and visitor-facing behavior on every affected service.

## 5. Scope exclusions

No merge, deployment, production configuration/secret access, database writes, live provider calls, Gold Star promotion, or unrelated workflow changes. No weakening, disabling, or circumventing of the System Invariant Lock or canonical identity checks.

## 6. Current state

This branch is intentionally based on current `main` and contains this proposal record only. The prior R2 implementation remains isolated in draft PR #2961. No protected source has been changed on this constitutional branch yet.


## 7. Dependency review — R1 is a prerequisite, not optional scope

A source comparison against the current `main` baseline confirms that the prior R2 candidate is stacked on R1 and cannot be transplanted as an R2-only patch without its evidence contract:

- R1 branch `6f81810e3ffdbcdab156bd407bef9f334774c702` is 13 commits ahead of current `main`.
- R1 adds `provider_evidence.py`, which the R2 protected-core receipt wrapper imports and calls.
- R1 also establishes the shared receipt schema and Provider Bank evidence integration that R2 extends with `transport_kind` and `retry_policy`.
- R1 changes `provider_bank.py`, which R2 further modifies to disable SDK retries on every call and record SDK-level outcomes.
- R1 changes `main.py` to bind request identity and transport evidence; R2 separately updates its protected-core source pin.
- R1's exact-head dedicated workflow passed 9 focused tests and 237 protected visitor/provider regressions on its recorded candidate. Its PR-wide suite was not fully green at the last recorded snapshot, and PR #2960 remains open/draft/unmerged.

**Consequence:** A fresh constitutional candidate based on current `main` must include the accepted R1 prerequisite slice plus R2, or the R2 receipt instrumentation will import a missing module and its Provider Bank changes will lack the shared evidence contract. The R1 prerequisite is therefore directly related dependency scope, not an unrelated addition.

**Revised candidate shape (proposed, not yet implemented):**
1. Port R1's six-file dependency slice from its reviewed branch.
2. Port the R2 SDK retry and receipt changes.
3. Update the canonical protected-core payload digest and both runtime/application blob pins.
4. Update both exact-core QA files (`QA/V487_94_SPECIALIST_PIPE_INTEGRITY_QA.py` and `QA/V488_SAFETY_BOUNDARY_QA.py`) while preserving all four existing blob/pin assertions.
5. Reuse the existing R1 and R2 dedicated acceptance workflows; no additional acceptance workflow is currently justified.

**Approval boundary:** This dependency review changes the proposed candidate shape. No protected source modification has been made on the constitutional branch. The exact combined R1+R2 candidate diff must be reviewed and explicitly approved before implementation. Existing R1/R2 draft PRs remain unchanged.


## 8. Exact candidate inventory and acceptance status — 2026-12-23

The reconciled combined candidate is **13 files**:
- R1 prerequisite slice (6): `.github/workflows/r1-provider-evidence.yml`, `main.py`, `pinecone_retrieval_budget.py`, `provider_bank.py`, `provider_evidence.py`, `tests/test_r1_provider_transport_receipts.py`.
- R2 delta (8), with three shared paths already counted: `.github/workflows/r2-sdk-retry-honesty.yml`, `guide_runtime.py`, `main.py`, `provider_bank.py`, `provider_evidence.py`, `tests/test_r2_groq_sdk_retry_honesty.py`, `tests/test_r2_legacy_groq_sdk_receipts.py`, `use_core.py`.
- QA maintenance (2): `QA/V487_94_SPECIALIST_PIPE_INTEGRITY_QA.py`, `QA/V488_SAFETY_BOUNDARY_QA.py`.

The exact R2 branch's current core blob is `a62b334b51800a2634cd4229efd2abbb59bd984f`; this is a reference only. All four QA expectations must be set to the exact final candidate core blob SHA after candidate assembly.

### Latest exact-head CI adjudication

- R1 dedicated acceptance passed. Its PR-wide run remains red only on the stale test `test_gold_star_branch_family_runs_consolidated_github_qa` (357 passed, 4 skipped, 1 failed). Historical review establishes that the test asserts a removed `push.branches` literal; feature-branch validation is now owned by `pull_request`. Correct the test contract separately; do not restore the removed push trigger.
- R2 dedicated acceptance passed. PR-wide V487 and V488 failed on stale core SHA pins. The ordinary-PR System Invariant Lock rejection is expected for a protected-core change and is not a candidate acceptance pass. Historical failure inventory was cancelled and remains UNVERIFIED.
- Neither stacked draft PR is merge-ready on this evidence.

### Authorization and release boundary

The previously authorized R2-only process does not authorize implementation of the materially expanded 13-file R1+R2 candidate. The combined candidate remains proposal-only pending explicit steward approval of this exact scope. The unrelated R1 test-contract correction is also outside this 13-file scope and requires its own implementation authorization. No merge, deployment, production configuration/secret change, database write, or live provider call is authorized by this proposal update.
