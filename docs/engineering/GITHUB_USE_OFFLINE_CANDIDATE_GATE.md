# USE Offline Candidate Gate

**Workflow:** `.github/workflows/use-offline-candidate-gate.yml`  
**Scope:** Candidate-only offline validation; no production deployment or live acceptance  
**Permissions:** `contents: read`  
**Evidence:** SHA-bound Markdown and JSON artifact, retained 30 days

## Candidate identity

- Pull requests to `main` are checked out at the PR head SHA, not a mutable branch name.
- Manual dispatch requires an explicit candidate SHA.
- The workflow verifies that the checkout's HEAD exactly matches the supplied/derived SHA and rejects malformed SHA values.

## Offline validation inventory

1. Compile application, Guide, Gold Star and safety modules.
2. Gold Star registry validation.
3. General Guide composition and HRN relational-return QA.
4. Local problem-boundary and power/responsibility API smoke contracts.
5. Selected Guide and Gold Star regression tests from the existing QA consolidation suite.
6. Deterministic safety boundary QA and safety state-machine regressions.

Commands are adapted from the inspected `github-qa-consolidation.yml` workflow. Specialized workflows remain in place; this gate does not replace their broader or workstream-specific coverage.

## Evidence semantics

The artifact includes candidate SHA, run URL/ID, workflow job outcome, offline scope and an explicit statement that live release readiness is not established. A failed QA job still emits evidence when the report step and artifact upload remain available. Artifact/report absence, workflow skip, cancellation, or a missing run is not a pass.

## Boundaries and gaps

- This gate does not exercise live provider credentials, external retrieval services, Render service identity, production WordPress, visitor acceptance, deployed configuration, or live health.
- It is not yet a branch-protection required check; the PR status name and event behavior must be observed and validated first.
- The workflow ran successfully on exact candidate SHA `3f67d0feb6908bb6792e39fba4cf04d128ff91c5` (run 47277041109). Its nine mandatory full-offline manifest suites passed, and a per-suite SHA-bound `full-suite-report.json` was included in the uploaded evidence artifact. The gate is still a curated offline pilot, not a comprehensive workflow portfolio gate.
- It must not be used as sole release approval. Live acceptance remains a separately controlled, explicit operation.
