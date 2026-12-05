# Live and Provider Workflow Source Audit — Initial Findings

**Branch:** `engineering/github-use-release-control-foundation`  
**Audit date:** 2026-12-04  
**Status:** Initial targeted review; not a complete audit of all 117 workflows

## Confirmed high-impact behaviors

### Manual-only production visitor / browser acceptance

- `guide-healthy-community-live-e2e.yml`: manual dispatch; waits for exact commit/version on primary Render API, then runs real WordPress visitor/browser checks. Primary provider-budget concurrency group. Browser captures artifacts.
- `guide-gate1-calibration-live.yml`: manual dispatch; resolves current production `main` SHA and submits exactly one real visitor question through live Guide.
- `guide-reversible-experiment-live-qa.yml`: manual dispatch; verifies exact primary production SHA, then performs visitor UI/API POST acceptance with substantive response and doorway structure checks.
- `contemplative-accountability-live-acceptance.yml`: manual dispatch; waits for exact SHA on primary and then real mobile WordPress visitor acceptance.
- `noncoercive-support-live-acceptance.yml`: manual dispatch; primary live acceptance; inspect remaining job steps for exact request count/negative controls before budgeting.
- `nonprofit-mission-care-live-visitor-acceptance.yml`: manual visitor acceptance with evidence artifact; review exact target and call count before dispatch.
- `gold-star-v2-qa-live-acceptance.yml`: manual dispatch, but targets a dedicated Render QA URL `living-archive-gold-star-v2-qa.onrender.com`; provider capture and browser acceptance are bounded. This is not the main primary or mirror URL, but it is still a live external service and must be excluded from offline candidate orchestration.
- `source-attribution-correction-live-acceptance.yml`: PR branch path runs a deterministic local candidate API on localhost with provider mode forced deterministic and Pinecone bypass enabled; it sends candidate POSTs locally. On push to main, it verifies exact primary deployment and calls production visitor API. The workflow name hides two distinct risk profiles; classification must be event-sensitive.
- `institutional-learning-visitor-recovery-e2e.yml`: despite “visitor” in the name, the browser test uses a mocked UI continuity test; offline contract checks plus mock browser, not live WordPress visitor API.

### Provider-backed capture with explicit authorization

- `responsible-intervention-candidate-provider-capture.yml`: manual dispatch only, main branch only, and requires explicit boolean `authorize_capture=true`; comments and assertions describe 26 provider calls (13 matched pairs). It injects Groq/Pinecone secrets and uploads blind-review evidence plus a separate unblinding artifact. This is a high-cost research capture, not CI.
- Other provider-capture workflows should be inspected for the same explicit branch, authorization, call-budget, secret handling, and artifact protections before any invocation.

## Governance implications

- A workflow's trigger and job-level `if` must both be inspected. Manual-only at the top level is not sufficient if an input or ref gate is missing.
- Exact SHA waiting is a safety check, but on PR branches it can deadlock or intentionally fail if the target service is not deployed to that SHA. Do not auto-deploy to satisfy it.
- Some workflows combine offline candidate validation and live acceptance in one file; the candidate gate must call only explicitly extracted offline steps or independent test suites, not dispatch the combined workflow.
- Live browser tests may have higher visitor-impact surface than direct API tests; all require manual target and budget review.
- A dedicated QA Render service still has external side effects/costs and is not equivalent to a local hermetic test.

## Safe candidate-gate exclusions

Do not automatically invoke:
- any workflow waiting for `https://living-archive-backend.onrender.com` or `https://living-archive-backend-mirror.onrender.com`;
- workflows calling `/api/query` or `/api/query-stream` on a deployed service;
- Playwright suites against the public WordPress visitor UI;
- any workflow with provider credentials or live capture budgets;
- Render QA endpoints unless explicitly approved as a separate test stage;
- workflows that perform deployment, secret rotation, or mutation.

## Remaining work

Continue the workflow-by-workflow audit to capture exact request counts, endpoint lists, concurrency locks, and candidate-safe job splits. No live workflow was dispatched during this audit.
