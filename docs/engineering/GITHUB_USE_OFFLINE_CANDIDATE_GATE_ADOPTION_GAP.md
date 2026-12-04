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
