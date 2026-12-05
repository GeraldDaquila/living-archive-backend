# GitHub USE Verification Architecture — Workflow Risk and Candidate Gate

**Status:** Engineering proposal / audit finding; not production policy  
**Branch:** `engineering/github-use-release-control-foundation`  
**Scope:** Candidate verification and release evidence only  
**Safety boundary:** No Render deployment, live provider call, visitor POST, production configuration change, or branch-protection mutation is authorized by this document.

## Executive finding

The repository already has a broad, overlapping Actions portfolio. The immediate need is not to add another workflow blindly; it is to make the portfolio legible and introduce a single, candidate-SHA-bound evidence summary after workflow classification. Existing checks remain authoritative until their coverage, trigger semantics, and outcomes are reconciled.

A sampled audit confirms at least four materially different workflow classes:

1. **Offline candidate/PR checks:** compile, registry validation, deterministic QA, unit/regression tests. Examples: `github-qa-consolidation.yml`, `safety-standalone-validation.yml`, `use-preflight-integrity.yml`, `guide-live-evaluation-runner.yml`, `use-resilience-regression.yml`.
2. **Live, low-cost GET identity/readiness probes:** scheduled or push-triggered checks that contact deployed Render services. Examples: `safety-production-readiness.yml`, `live-guide-dual-service-e2e.yml`. These are production-touching even when they do not query visitors or providers.
3. **Live provider-budgeted evaluations:** manual workflow dispatch, waiting for exact deployed SHA/version and invoking production API/provider-backed evaluation. Example: `guide-live-evaluation.yml`.
4. **Live visitor acceptance:** visitor-style POST calls to the primary API after live evaluation. Example: `live-gold-star-visitor-smoke.yml`.

This classification is an initial sampled audit, not a claim that all 117 workflow files have been fully reviewed.

## Candidate verification tiers

### Tier A — Offline, mandatory candidate checks

Run on PR/candidate SHA in GitHub-hosted runners only:

- Checkout exact candidate commit; print and persist full SHA.
- Python syntax/compile checks on affected runtime and modules.
- Gold Star / canonical registry integrity checks.
- Deterministic boundary QA and targeted contract tests.
- Selected regression suites plus relevant safety, resilience, and runtime-boundary tests.
- No production URLs, provider credentials, Render API, or secrets.
- Tests must be pinned to repository contents and not rely on mutable `main` as a second source.

### Tier B — Offline broad regression and evidence

- Execute broad non-provider regression suites with explicit timeouts.
- Record command, exit status, start/end, candidate SHA, Python/dependency versions, and suite selection.
- Publish machine-readable JSON and human-readable Markdown artifact.
- If a suite is omitted, unavailable, timed out, or not triggered, label it **PENDING / NOT RUN**, never PASS.
- Distinguish targeted green from broad readiness.

### Tier C — Live acceptance (separate approval boundary)

Only after a candidate is reviewed and intentionally deployed to an approved non-production target or explicitly selected live target:

- GET-only service identity/readiness checks first.
- Exact SHA/version/fingerprint assertion; do not infer identity from health status alone.
- Provider-backed evaluation must be manual, budgeted, and clearly target-labeled.
- Visitor POST smoke is a separate final acceptance step, rate-limited and explicitly initiated.
- No workflow should automatically chain a PR candidate into Render deployment or production visitor traffic.

## Evidence summary contract

The future candidate gate should emit one report with:

- `candidate_sha` and source branch/PR identity
- workflow/check names and classification (offline / live GET / provider / visitor)
- expected vs observed status
- outcome: PASS / FAIL / PENDING / SKIPPED / NOT APPLICABLE
- exact run URL and artifact URL where available
- whether a live service/provider/visitor was touched
- explicit release conclusion: `candidate_verified` only if every required offline check is PASS and no required check is missing or pending
- separate `live_acceptance` field; never fold it into offline CI status

## Trigger and governance risks found in sampled workflows

- `safety-production-readiness.yml` is scheduled every 10 minutes and performs repeated live readiness reads. It is a monitor, not candidate validation.
- `live-guide-dual-service-e2e.yml` is triggered by pushes to `main` and performs live audit reads. A future CI consolidation must not accidentally invoke it for arbitrary candidate branches.
- `guide-live-evaluation.yml` is manual-only, provider-budgeted, and waits for the exact version/SHA to be deployed to the selected service. It must remain outside automatic candidate gating.
- `live-gold-star-visitor-smoke.yml` includes visitor POSTs against primary production and is triggered manually or by successful live evaluation. Keep this distinct from routine CI and do not run during the isolated foundation work.
- `github-qa-consolidation.yml` runs broad offline checks and has both PR and selected branch push triggers. It is a useful anchor, but its selected test list is not proof of complete repository-wide coverage.
- Multiple specialized workflows overlap and have different path filters. A check may be absent because paths did not match, not because the code was tested.

## Safe next implementation sequence

1. Complete inventory of all workflow filenames, trigger types, branch/path filters, permissions, live endpoints, provider/visitor calls, and test commands.
2. Map workflow coverage against candidate Tier A/B suites; identify duplicate coverage and gaps without deleting or weakening checks.
3. Implement a small offline evidence-report script and its unit tests on this isolated branch.
4. Add a candidate-only workflow that calls the report script and runs only Tier A/B. Initially manual/PR-only with no live endpoints.
5. Run it against a branch commit and inspect its artifacts and failure behavior.
6. Only then propose required branch protection checks for review. Do not activate rules until check names are stable, successful, and verified against PR event semantics.

## Explicit exclusions

This initiative must not:
- modify `main.py` production source on `main`;
- merge or push this branch to `main`;
- alter Render service settings, auto-deploy, environment variables, secrets, or deployment targets;
- repurpose USE2-Mirror as staging;
- change the safety staging branch/service;
- trigger provider evaluation, visitor POST smoke, or deployment;
- report a release-ready state from partial or downstream green checks.

## Current conclusion

The architecture is feasible and safer than using a live mirror as a test environment. However, the candidate gate is not yet implemented and the complete 117-workflow inventory is still pending. The current isolated foundation documents are governance scaffolding, not a release pipeline.
