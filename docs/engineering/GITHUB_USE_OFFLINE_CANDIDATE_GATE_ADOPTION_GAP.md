# USE Offline Candidate Gate — Adoption Gap and Closure Plan

**Audit date:** 2026-12-04  
**Current candidate:** `14ea5bf1629ce16ac555b2b00d63797aeb261407`  
**Related draft PR:** #2596  
**Status:** Engineering finding; no release or governance approval implied

## Confirmed current state

- The new `USE Offline Candidate Gate` completed successfully against the exact candidate SHA.
- Compile, registry validation, Guide composition QA, HRN relational-return QA, local API smoke contracts, selected Guide/registry regression, deterministic safety QA, and safety state-machine tests passed.
- Safety state-machine suite reported 37 passed.
- A SHA-bound Markdown/JSON evidence artifact was uploaded and inspected.
- PR #2596 remains draft, open, and unmerged; evidence updates and comments have been added as the pilot evolved.
- The successful result is offline candidate evidence only. It does not establish live provider behavior, deployed runtime identity, visitor acceptance, deployment readiness, or production release readiness.

## Material design/implementation discrepancy

The design documents describe a reviewed suite manifest and complete workflow-to-source coverage map as prerequisites for a durable unified candidate gate. The current gate now uses a source-controlled manifest runner for nine mandatory full-offline suite records, alongside its curated pilot checks. This is a meaningful improvement, but the manifest and selected suite commands still require broader workflow-to-test coverage review.

This is acceptable for an explicitly scoped first pilot, but not yet sufficient to claim a comprehensive USE gate:
- selection is manually maintained and can silently lag new tests/workflows;
- the manifest has explicit fail-closed result semantics, but it is not yet a complete portfolio map and must be kept current with suite ownership and source coverage;
- workflow coverage is only sampled, despite the repository having 117 workflow files;
- the gate aggregates its nine declared mandatory offline manifest suites, but not every established offline workflow/check in the 117-file portfolio;
- a successful run proves the declared selected suites passed on this exact SHA, not that the gate has complete or durable portfolio coverage.

Do not solve this by automatically chaining or copying live/provider/visitor workflows into CI.

## Closure sequence

### A. Make the pilot claim precise
Keep PR #2596 draft. Describe it as a successful first offline candidate-gate pilot with a curated suite, not the universal USE release gate. Keep its explicit non-release-certification wording.

### B. Build the source-of-truth suite manifest
Create a versioned machine-readable manifest of required offline candidate suites, each with:
- stable suite ID and responsible domain;
- exact command or test collection;
- rationale and source/workflow coverage mapping;
- timeout and expected artifact/report;
- required/optional status;
- offline/live classification and external side-effect declaration;
- explicit handling for unavailable, skipped, timeout, and failure states.

### C. Finish workflow classification before consolidation
For all 117 workflow files, inspect triggers, branch/path filters, permissions, secrets, checkout/ref behavior, commands, endpoints/HTTP methods, artifacts, concurrency, and side effects. Classify each as offline, live GET monitor, provider-backed, visitor traffic, deploy/mutation, or unclear. Names alone do not establish safety. Preserve existing workflows until separately reviewed.

### D. Add tested evidence aggregation
Prefer a repository-local reporter consuming the manifest and per-suite results. Unit-test it for:
- exact candidate SHA binding;
- zero/missing suite evidence;
- skipped or pending mandatory suite;
- timeout and failed command;
- malformed/missing artifact;
- stale report from another SHA/run;
- no false-green when only downstream steps pass;
- separate offline candidate outcome from live acceptance outcome.

### E. Repeat validation and independent review
Run the candidate gate on multiple isolated candidate SHAs, including a deliberate test-only failing candidate and a documentation-only change to prove trigger semantics. Inspect reports/artifacts and verify the gate fails closed. Obtain an independent review before proposing adoption.

### F. Adoption remains a separate decision
Only after the manifest, full inventory, failure-path tests, repeat runs, and review are complete should a proposal identify stable required status checks and staged branch-protection changes. Do not apply branch protection, merge this foundation, deploy, or run live acceptance as part of this work without explicit authorization.

## Decision

**Current status: pilot passed and exact-head revalidated on `14ea5bf1629ce16ac555b2b00d63797aeb261407`; gate adoption pending.**  
Production, Render configuration, secrets, branch protection, main branch, and live visitor/provider systems remain untouched.


## Follow-on audit checkpoint (2026-12-04)

### Workflow portfolio source-level findings

The 117-workflow inventory remains a first-pass inventory, not a completed file-by-file audit. Targeted source inspection confirms the portfolio contains materially different lanes:

- Manual production visitor tests that wait for exact primary service commit/version and then submit real visitor requests (e.g. healthy-community live E2E, Gate 1 calibration, reversible-experiment acceptance, contemplative-accountability acceptance).
- Provider-backed candidate capture workflows with explicit authorization inputs, provider credentials, and defined call budgets. These are research/live lanes, not general CI.
- Event-sensitive mixed workflows such as source-attribution-correction: PR path can run a deterministic local candidate API, while push-to-main path waits for primary production identity and sends production visitor requests.
- Mocked browser continuity workflows that look live by name but use intercepted APIs and local/mock rendering.
- Scheduled production readiness monitoring and primary/mirror GET checks, which touch live services but are not visitor acceptance or candidate tests.

Therefore workflow classification must be by trigger/job/step and external side effect, not filename alone. Live/provider/visitor, Render QA, deploy/mutation, and scheduled service probes remain excluded from automatic candidate-gate orchestration.

### Database-backed test closure

The PostgreSQL schema contract workflow is now candidate-ref dispatchable and runs a disposable PostgreSQL 18 service, sets `TEST_DATABASE_URL`, installs psycopg/pytest, and executes `tests/test_gold_star_ledger_schema.py`. It is isolated CI, not production DB access. However the 22 PostgreSQL skips in full pytest are not necessarily all covered by this single schema test. Before claiming closure, inventory the exact skipped test IDs and confirm whether a separate isolated disposable-DB suite can run them; do not conflate schema-contract success with broad ledger integration coverage.

### Evidence boundary

Exact-head green run set on `14ea5bf1629ce16ac555b2b00d63797aeb261407` establishes selected offline candidate gate and broad pytest outcomes for that revision. Documentation-only audit commits after it do not have fresh CI runs returned by the GitHub run lookup. Report the exact tested SHA in every claim; do not carry green status forward as an exact-head CI statement without new runs.

### Remaining concrete blockers to adoption

1. Full 117-workflow source classification with event-sensitive trigger and external-side-effect metadata.
2. Manifest-to-workflow-to-test traceability and missing/conditional coverage identification.
3. Reporter semantics/failure-path contract testing; successful-path evidence alone is insufficient.
4. Deliberate negative candidate run to verify mandatory suite failure blocks the workflow and evidence report does not false-green.
5. Exact skipped PostgreSQL test inventory and isolated test-database execution plan.
6. Stable required-check event/name behavior and independent review before any branch rules proposal.

No workflow dispatch was used for live services; no production, Render, secret, deployment, or branch-protection changes made.
