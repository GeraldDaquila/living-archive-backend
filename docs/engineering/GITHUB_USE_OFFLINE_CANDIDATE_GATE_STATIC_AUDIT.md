# USE Offline Candidate Gate — Static Audit Record

**Audit date:** 2026-12-04  
**Workflow:** `.github/workflows/use-offline-candidate-gate.yml`  
**Inspected revision:** `85badff61b93a124f8237ad1aa89093329c62a87`  
**Status:** Static review only; no workflow run or runner validation

## Findings

### Correct controls present
- `permissions: contents: read`
- PR validation uses `github.event.pull_request.head.sha`, rather than the mutable branch label.
- Manual dispatch requires a candidate SHA input.
- The workflow verifies checkout HEAD equals the expected SHA and checks a 40-hex SHA shape.
- No production URLs, provider secrets, deployment action, or live visitor POST command appears in the workflow.
- Offline test commands are drawn from inspected existing QA workflow sources.

### Blocking issue found during review
The current workflow defines `offline-qa` as a single job. Its report-generation step uses `if: always()` at the **step** level and exports `QA_OUTCOME: ${{ job.status }}`. At step evaluation, `job.status` may not be the reliable way to represent the preceding failed command; and because later steps run with `always()`, GitHub job finalization semantics should be verified. The report is informational and must not substitute for the workflow conclusion/status.

### Evidence/report caveat
Artifact upload path is the report directory, which is generated in the report step. If checkout or runner setup fails before the report step executes, no artifact is guaranteed. This is acceptable as a limitation only if missing evidence is explicitly non-pass.

### Next hardening
- Split validation into a test job and a separate `if: always()` reporter job that downloads/collects test status through `needs`, preserving the exact candidate SHA.
- Make reporter job always run after validation and explicitly serialize suite states (PASS/FAIL/NOT RUN), avoiding a single ambiguous aggregate.
- Add a tiny isolated contract test for reporter JSON fields and SHA format.
- Validate YAML syntax and workflow expressions in a runner or local workflow linter.
- Run the workflow on the engineering branch via an explicitly non-live trigger, inspect logs/artifact, then only consider a PR.
- Do not add it to required branch protection until event/check-name reliability is demonstrated.

No production release readiness is established by this audit.
