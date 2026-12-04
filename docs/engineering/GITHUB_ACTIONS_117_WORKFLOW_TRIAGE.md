# Actions Workflow Inventory — 117-file index and risk triage

**Branch:** `engineering/github-use-release-control-foundation`  
**Audit date:** 2026-12-04  
**Source:** GitHub repository directory listing at this branch  
**Verified count:** 117 YAML workflow files in `.github/workflows/`

## Triage

The filenames suggest the portfolio is primarily specialized contract/QA/regression workflows, with some explicit provider/live acceptance, visitor E2E, operational monitoring, and release/registry publication. Names alone are not sufficient to assign a workflow as safe or offline; the actual YAML must be reviewed.

### First-pass live or production-touching review queue

These names warrant explicit source inspection before any workflow consolidation, required-check policy, or broad dispatch:

- `safety-production-readiness.yml`
- `live-guide-dual-service-e2e.yml`
- `guide-live-evaluation.yml`
- `live-gold-star-visitor-smoke.yml`
- `guide-healthy-community-live-e2e.yml`
- `guide-gate1-calibration-live.yml`
- `guide-reversible-experiment-live-qa.yml`
- `gold-star-v2-qa-live-acceptance.yml`
- `contemplative-accountability-live-acceptance.yml`
- `noncoercive-support-live-acceptance.yml`
- `nonprofit-mission-care-live-visitor-acceptance.yml`
- `institutional-learning-visitor-recovery-e2e.yml`
- `source-attribution-correction-live-acceptance.yml`
- `responsible-intervention-candidate-provider-capture.yml`
- `stewardship-paternalism-candidate-provider-capture.yml`
- `general-guide-provider-budget-qa.yml`
- `provider-gateway-secret-rotation.yml`
- `provider-health-latency-budget.yml`
- `provider-quota-admission-diagnostics-qa.yml`
- `guide-provider-exhaustion.yml`
- `guide-provider-diagnostics-and-pathway-attribution.yml`

This is a filename-based queue only. Some may be mocked, offline, manual-only, or candidate capture; inspect triggers, URLs, secrets, methods, and side effects before treating them as live.

## Full filename index

The exact 117 workflow names were retrieved from the repository directory API. This inventory deliberately does not reproduce all filenames inline because GitHub's directory listing is the authoritative live index:
https://github.com/GeraldDaquila/living-archive-backend/tree/engineering/github-use-release-control-foundation/.github/workflows

## Completion criteria for full audit

For every workflow, record:

- filename and workflow display name
- trigger event(s), schedule, branch and path filters
- permissions, secrets, environments, concurrency, cancellation
- checkout ref / SHA behavior
- commands and suites invoked
- live external hosts, HTTP methods, endpoints, request count/retry pattern
- provider API or visitor POST involvement
- deploy/config mutation involvement
- artifact/report behavior and retention
- whether suitable as required PR status check
- overlapping coverage and gaps
- safe classification: offline CI, live GET monitor, provider-backed, visitor traffic, deploy/mutation, unclear

No workflow should be disabled, rewritten, or made a required check based on name-only classification.
