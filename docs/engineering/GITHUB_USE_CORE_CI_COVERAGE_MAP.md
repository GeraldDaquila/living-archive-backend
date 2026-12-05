# Core USE CI Coverage Map — Sampled Workflow Audit

**Branch:** `engineering/github-use-release-control-foundation`  
**Audit date:** 2026-12-04  
**Scope:** Source-inspected representative offline workflows; no Actions run dispatched

## Existing offline coverage anchors

| Workflow | Coverage class | Candidate safety | Main caveat |
|---|---|---|---|
| `github-qa-consolidation.yml` | Registry/static QA, General Guide QA, selected Gold Star/Guide regressions, deterministic safety | Offline GitHub runner | Broad but selected test inventory; paths and push branches differ |
| `gold-star-v2-contract.yml` | Gold Star contracts, extensive regression, objective integrity, simulated evaluation artifact | Offline | Does not represent all runtime/visitor/provider behavior |
| `safety-standalone-validation.yml` | Safety compile, deterministic QA, state-machine tests | Offline | Focused safety slice |
| `use-preflight-integrity.yml` | Registry validation, Gold Star lesson/transfer review, response-floor and AI role doorway tests | Offline | Narrow path triggers and split dependencies |
| `use-ecosystem-randomized-resilience.yml` | Seeded resilience simulation, provider/quota, ASGI, execution boundary, retrieval, safety and transport suites | Offline synthetic tests | Manual or path-filtered; no always-on candidate coverage |
| `use-runtime-recovery.yml` | Runtime identity/recovery, lazy embeddings, visitor failure containment | Offline | No explicit timeout on every step |
| `use-retrieval-navigation-integrity.yml` | Retrieval/navigation unit regressions | Offline | Focused test file |
| `use-resilience-regression.yml` | Boundary resilience unittest | Offline | Focused test file |
| `safety-cross-instance-probe-contract.yml` | Local peer-probe, safety session/readiness, monitor workflow tests | Offline | Workflow tests do not imply actual deployed cross-instance probe passed |
| `guide-provider-exhaustion.yml` | Provider exhaustion regression | Offline | Selected tests only |
| `general-guide-provider-budget-qa.yml` | Bounded provider budget tests | Offline | Selected tests only |
| `provider-quota-admission-diagnostics-qa.yml` | Quota admission diagnostics | Offline | Focused contract |
| `provider-gateway-secret-rotation.yml` | Current/previous secret overlap and rejection contract | Offline | Tests rotation logic; does not rotate deployed secret |
| `guide-response-render-contract.yml` | Node render, semantic chunking, mobile presentation contract | Offline | Front-end path filters are not fully aligned across push and PR |
| `fsd-two-quantum-contract.yml` | FSD contract/runtime/API/provider-operation tests | Offline | Separate product slice; path and branch restricted |
| `ei-standalone-validation.yml` | PHP syntax, registry JSON, EI provenance/expiry, fail-closed update, location and disposable WP REST integration | Offline disposable WordPress | External tool downloads; no production WP service used |

## Observed trigger risk

- Several PR workflows use path filters; when no matching path is touched, no workflow run exists. That absence must not be interpreted as a green check.
- Specialized push branches can yield useful workstream feedback but do not guarantee main/PR coverage.
- `github-qa-consolidation.yml` includes manual dispatch, path-filtered PR, and selected branch push; it is a good reusable suite source but not a stable required-check policy until run names/event behavior are tested.
- The sampled workflows generally use `contents: read`, which is a positive least-privilege baseline.
- `use-ecosystem-randomized-resilience.yml` and some broad contract workflows use manual dispatch; manual success should be attached to the exact candidate SHA and evidence artifact rather than treated as an evergreen pass.

## Proposed minimum mandatory Tier A candidate suite

This is a proposal to validate in the new gate—not a claim that the exact commands have already passed on the engineering branch:

1. Python compile/static module set and registry validation.
2. `github-qa-consolidation` deterministic QA and selected Guide/Gold Star regression tests.
3. Gold Star v2 shared-contract suite including objective-integrity and simulation-only artifact.
4. Safety deterministic boundary and state-machine suite.
5. USE ecosystem randomized resilience and core ASGI/provider/quota/execution-boundary contracts.
6. Runtime recovery and visitor failure containment.
7. Retrieval/navigation integrity.
8. Front-end response-render and semantic/mobile presentation checks.
9. PHP/EI standalone validation if the changed files or release scope includes the EI plugin.
10. Candidate SHA and evidence-report contract tests.

## Coverage management

Maintain the suite manifest as a source-controlled file with:
- suite ID, workflow source, command(s), files/domains covered
- mandatory or conditional status
- expected runtime and timeout
- exact dependency/install commands
- offline-only assertion and forbidden external targets
- evidence artifact and pass/fail semantics
- trigger-independent dispatch method

Do not duplicate all workflow commands in a single unmaintainable monolith. The candidate gate should call documented scripts/suite IDs, while existing specialized workflows remain intact. Before making any existing status required, confirm it is consistently emitted on all relevant PR events and does not depend on branch/path filters that can silently skip it.

## Current state

This map is based on inspected workflow source. No test suite was executed in this audit step. All live workflows remain uninvoked; Render and production configuration remain untouched.
