# USE GitHub Workflow Inventory — Initial Control Review

**Date:** 2026-12-04  
**Repository baseline:** `main` at `91a35f4351d0ac4be4a8a87018277c7e14ba588f`  
**Scope:** Read-only inspection of workflow names, triggers, and selected workflow definitions. No Actions were dispatched and no live endpoints were intentionally probed by this audit.

## Inventory facts

- `.github/workflows/` contains 117 workflow YAML files.
- The current workflow estate includes a broad QA consolidation workflow, separate deterministic safety validation, scheduled production-readiness probes, manual provider-backed live evaluations, and live visitor smoke tests.
- Workflow count alone is not evidence of effective coverage or required-check enforcement. Need assess overlap, status naming, path filters, job dependencies, skipped/pending behavior, and whether each PR's relevant checks are actually required.

## High-value examples inspected

### Offline / candidate-safe checks
- `github-qa-consolidation.yml`: PR/path-triggered compilation, registry validation, deterministic QA, and a substantial selected regression suite. Includes safety checks; read-only repository permission; concurrency cancels prior same-ref run.
- `safety-standalone-validation.yml`: compile and deterministic safety boundary/state-machine tests. Runs in GitHub-hosted runners; no persistent server or Render deployment.
- `use-preflight-integrity.yml`: registry and runtime boundary tests on selected PR changes, but currently has path-scoped triggers.

### Live or service-touching checks — guard carefully
- `safety-production-readiness.yml`: scheduled every 10 minutes and manual; probes the primary service and, for non-PR runs, the mirror. It performs repeated HTTP readiness reads and chained checks. Treat as live-service monitoring, not candidate CI.
- `guide-live-evaluation.yml`: manual-only provider-backed evaluation against a selected primary or mirror service; first waits for exact runtime commit/version, then executes live evaluation and uploads evidence. It is intentionally provider-budgeted.
- `live-gold-star-visitor-smoke.yml`: manual or workflow-run-triggered production smoke that confirms deployed commit and sends visitor-like POST queries to the primary. This is production traffic and must remain separately gated, low-volume, and non-concurrent with provider evaluation.
- `live-guide-dual-service-e2e.yml`: production identity check against the primary and mirror; inexpensive audit GETs, not visitor query/provider calls, but still live-service touching.
- `guide-live-evaluation-runner.yml`: offline contract checks for live-evaluation scripts; does not itself run live evaluation.

## Proposed classification and gates

1. **Tier A — offline PR checks:** compile, deterministic unit/regression tests, schema/registry validation. Candidate SHA-bound; should be safe to run routinely.
2. **Tier B — broader offline acceptance:** full or domain suite with bounded runtime; evidence artifacts; must distinguish timeout, skipped, and partial outcomes.
3. **Tier C — staging integration:** only candidate deployment or staging endpoint; isolated credentials/data; never production by default.
4. **Tier D — production health/identity GETs:** separate monitoring lane; read-only and rate-bounded; no automatic promotion authorization by itself.
5. **Tier E — production/provider-backed visitor evaluation:** explicit manual approval, exact target/commit validation, strict concurrency and budget limits, clear warning that real production API/provider calls occur.

## Immediate risks / control gaps to address by proposal

- GitHub reports `main` branch protection disabled; no required checks enforced. Thus a workflow can be green without being a merge gate.
- Existing workflows have different path filters; changes may fail to trigger the intended set or trigger multiple overlapping suites. Need build a change-to-check map and validate coverage before consolidation.
- The scheduled readiness workflow touches primary/mirror every ten minutes. Confirm that its GET probes remain lightweight, non-mutating, and safe for visitor-facing capacity; do not add heavier probes to this cadence.
- Live provider/visitor workflows must never be called from general candidate verification by default.
- Existing workflow concurrency and cancellation settings need review for evidence loss, run races, and stale candidate authorization.
- Do not delete or disable existing workflows during the first consolidation pass. Wrap/aggregate proven checks first, then consider cleanup in a separately reviewed change.

## Next work (still isolated)

- Inventory all 117 workflow files in manageable batches and categorize triggers, path filters, commands, service references, secret references, artifacts, and concurrency.
- Establish workflow-to-source coverage and identify duplicate test commands without assuming duplicates are safe to remove.
- Propose a small candidate orchestrator that calls only Tier A/B checks initially, tied to exact SHA and emits a summary artifact.
- Validate it on a documentation-only / isolated branch, inspect Actions runs and artifacts, then on a non-production code candidate.
- Prepare (but do not apply) a branch-protection/ruleset design and staged promotion/rollback protocol.

## Non-actions

No Render configuration, environment variables, provider keys, live source, branch protection, main branch, mirror, or staging service settings were changed. No live provider evaluation or visitor POST smoke was dispatched.
