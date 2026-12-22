# CCP-001 — R2 Groq SDK Retry Honesty

**Status:** Process initiated; proposal record only.  
**Steward authorization:** Explicit authorization to initiate the separate constitutional change process received 2026-12-22.  
**Issue:** #undefined  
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
