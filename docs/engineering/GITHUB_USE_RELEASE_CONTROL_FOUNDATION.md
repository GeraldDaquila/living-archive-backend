# GitHub USE Release-Control Foundation

**Status:** Engineering proposal / isolated branch  
**Purpose:** Consolidate USE verification and release evidence into a dependable GitHub-centered control plane while preserving production runtime and visitor experience.

## Production protection contract

1. The Render paid primary service `living-archive-backend` remains the production runtime, tracking `main`. Do not change its service configuration, environment, deployment settings, source behavior, or deployment state as part of this initiative.
2. Do not push initiative changes to `main`, merge its PRs, or trigger a production deployment. All initial work stays on `engineering/github-use-release-control-foundation` and later isolated feature branches.
3. Do not repurpose or modify the free mirror as a test target. It currently tracks `main` and is a duplicate deployment, not an isolated candidate environment.
4. Keep safety staging on its existing safety branch and configuration unless a separately reviewed change explicitly authorizes a safe adjustment.
5. No production credentials, provider keys, or shared inter-service secrets may be printed, copied into repository files, or exposed in workflow logs. Audit variable names and references only unless a dedicated secret-handling procedure is approved.
6. A green targeted check is not proof of full readiness. Release evidence must distinguish targeted checks, regression checks, integration/live acceptance, and broader diagnostics; report skipped, pending, and failed checks explicitly.
7. Any eventual production promotion requires a reviewed PR, all defined required checks, a candidate fingerprint/source identity, pre-deploy baseline, post-deploy health/behavior checks, and a tested rollback route. This document itself does not authorize deployment.

## Current baseline observed

- Repository: `GeraldDaquila/living-archive-backend`
- `main` HEAD at audit: `91a35f4351d0ac4be4a8a87018277c7e14ba588f`
- Render primary: `living-archive-backend`, paid Starter, Oregon, branch `main`, auto-deploy enabled.
- Render free mirror: `living-archive-backend-mirror`, Singapore, branch `main`, auto-deploy enabled. Treat as production duplicate; do not use for experiments.
- Render free safety staging: `living-archive-safety-staging`, Singapore, branch `safety/standalone-deterministic-20261109`, auto-deploy enabled.
- A separate paid safety candidate service exists on that safety branch; configuration changes to it also remain out of scope until reviewed.
- Repository currently contains 117 workflow files under `.github/workflows/`.
- GitHub API reports `main` branch protection disabled and no required status checks enforced. This is a control gap; this initiative must not silently change protection settings or imply that they are already in place.
- Workflow path filters vary. A documentation-only commit on this isolated branch is intended to avoid code and deployment paths; verify actual Actions runs rather than assuming no workflow triggers.

## Proposed engineering phases

### Phase 0 — Baseline and protection
- Capture production/mirror/staging service identity, branch, deployment commit, source fingerprint where available, status, and health observations.
- Record current branch rules, workflow inventory, workflow triggers, required checks, secret references, and existing promotion/deploy mechanisms.
- Preserve a dated baseline; no production writes.

### Phase 1 — Workflow inventory and grouping
Classify existing workflows into:
- fast PR/commit checks;
- domain-specific deterministic contracts;
- regression and integration suites;
- live/staging acceptance checks;
- diagnostics, evidence generation, and manual/operator workflows;
- obsolete, overlapping, or weakly gated checks (recommendations only until reviewed).

Map each workflow to its trigger, scope/path filters, runtime, dependency installation, artifact outputs, and whether it calls a live service or uses credentials.

### Phase 2 — Unified candidate verification
Design a single candidate verification entry point that invokes existing checks without deleting or weakening them. It must:
- use exact candidate commit SHA;
- preserve separate targeted and broad-test results;
- fail closed for required checks;
- publish compact, durable evidence artifacts and a clear summary;
- bound runtime/retries and avoid uncontrolled provider/live-service calls;
- avoid concurrency conflicts and prevent stale runs from authorizing newer commits.

### Phase 3 — Staging and release readiness
- Validate the safety branch candidate in GitHub runners first.
- Use isolated staging only for tests that truly require a deployed API.
- Compare source/version/fingerprint and behavior against the recorded baseline.
- Establish a human-readable readiness report and rollback evidence.

### Phase 4 — Controlled governance proposal
- Propose (do not silently apply) branch protection/ruleset changes for `main`, with required checks chosen from proven stable workflows.
- Ensure admin bypass behavior, emergency repair path, and required checks are understood.
- Only after successful isolated validation, present a production-safe deployment plan for explicit approval.

## Acceptance criteria

- Production primary and visitor experience remain unchanged during foundation work.
- No initiative commit reaches `main` or triggers a primary deployment.
- Mirror is not used as experimental staging.
- Candidate checks report exact SHA and cannot pass based on downstream/partial green results alone.
- Failure, pending, skipped, and success states are clearly distinguished.
- Workflows do not expose secrets or perform uncontrolled live operations.
- No existing verification is removed or weakened without separate review and evidence.
- Rollback plan and production baseline are documented before any future deployment-control change.

## Scope boundary

This foundation is documentation and isolated engineering only. It does not change `main.py`, provider dispatch, visitor routes, Render configuration, environment variables, branch protection, or production deployment behavior.
