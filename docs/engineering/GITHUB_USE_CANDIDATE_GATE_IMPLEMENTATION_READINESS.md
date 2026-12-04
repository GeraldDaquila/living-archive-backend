# Candidate Gate Design — Implementation Readiness and Workflow Split

**Branch:** `engineering/github-use-release-control-foundation`  
**Audit date:** 2026-12-04  
**Status:** Design finding; no workflow dispatch or live test executed

## Finding: the safe candidate gate should be newly authored, not stitched from live workflow files

A further source review confirms the repo already has rich offline tests and several mixed workflows. Examples:

- `gold-star-v2-contract.yml`: PR and selected push triggers; local compilation, extensive contract/regression tests, objective-integrity test, simulated seven-case report artifact. This is a strong offline test anchor, but not a universal full-suite gate.
- `guide-response-render-contract.yml`: PR and push path filters; local Node contract and semantic/mobile presentation checks. Offline and candidate-safe.
- `guide-provider-exhaustion.yml`: local compile and focused provider-exhaustion regression. Offline.
- `provider-quota-admission-diagnostics-qa.yml`: focused pytest; no provider credentials or deployed endpoint in the sampled YAML. Offline.
- `provider-gateway-secret-rotation.yml`: tests secret overlap/rejection in a local pytest suite; does not perform an actual secret rotation in the sampled workflow. Offline test of rotation logic, not a secret mutation.
- `general-guide-provider-budget-qa.yml`: local bounded provider-budget tests; no live provider call shown in the sampled YAML. Offline.
- `guide-live-leverage-point-contract.yml`: despite “contract” in the name, it is a live production visitor workflow. It waits for the primary's release identity and makes two POST requests to `/api/query`. It is NOT offline CI.
- `nonprofit-mission-care-live-visitor-acceptance.yml`: manual-only, exact primary commit wait, one visitor POST, uploads full response evidence.
- `noncoercive-support-live-acceptance.yml`: manual-only, exact primary SHA wait, three visitor POST cases (target + two negative controls), with 2-second spacing and response validation.

## Candidate gate architecture

Implement an independent workflow with:
- PR event only (initially) and manual dispatch against a selected branch; no push-to-main trigger during proving.
- Explicit checkout of the tested PR merge SHA or dispatch SHA; print `git rev-parse HEAD` and assert it matches the event's expected SHA.
- `permissions: contents: read`; no environment secrets; no deploy permissions.
- Offline commands only: py_compile affected runtime modules, deterministic QA, selected broad contract suites, Node syntax and render tests, registry checks, local deterministic ASGI/HTTP tests.
- No external API base URL configured. If a test requires HTTP, bind to localhost and assert deterministic provider mode / Pinecone bypass in its test harness.
- Hard job timeout, explicit per-suite timeouts, artifact upload with `if: always()`, and evidence JSON even on failures.
- No `workflow_run` trigger from provider/live workflows; no `curl` to Render or WordPress; no `/api/query` POST against remote host; no Playwright visitor URL; no provider secret env.
- Required suite manifest committed with rationale and coverage map; any skipped required suite produces non-passing status.
- Gate conclusion reports only candidate offline verification, never live acceptance or deployment readiness.

## Check semantics

- PASS = command completed successfully for exact candidate SHA.
- FAIL = command ran and failed.
- PENDING = required evidence/check not yet run or still in progress.
- SKIPPED = trigger/path logic prevented execution; not a pass.
- NOT APPLICABLE = explicitly documented condition; not a pass for required suite.
- Candidate verification can be PASS only if every mandatory offline suite is PASS and the SHA assertion passes.
- Live acceptance is a separate field, initially `NOT RUN`.

## Safety gate before implementation

The exact offline commands and test set still need a complete dependency/path coverage map. Avoid starting with a giant hardcoded test list copied from one workflow: it may duplicate tests, omit new contract suites, or conceal pending checks. The first deliverable should be a reviewed suite manifest and a local evidence reporter with unit tests; then the workflow can consume it.

## Protection posture

No production branch protection, Render configuration, deploy automation, or provider/visitor acceptance was changed or invoked. The candidate-gate work remains on the isolated engineering branch.
