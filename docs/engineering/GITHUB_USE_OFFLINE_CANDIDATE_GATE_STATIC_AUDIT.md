# USE Offline Candidate Gate — Static Audit Record

**Audit date:** 2026-12-04  
**Workflow:** `.github/workflows/use-offline-candidate-gate.yml`  
**Inspected revision:** `14ea5bf1629ce16ac555b2b00d63797aeb261407`  
**Status:** Static review plus exact-head workflow execution; adoption remains pending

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


## Executed candidate evidence update (2026-12-04)

- Exact-head candidate gate run [47282556053](https://github.com/GeraldDaquila/living-archive-backend/actions/runs/47282556053) succeeded on `14ea5bf1629ce16ac555b2b00d63797aeb261407`.
- The run generated artifact `use-offline-candidate-evidence-14ea5bf1629ce16ac555b2b00d63797aeb261407` (artifact ID `15816324383`, SHA-256 `2410b1dd20ae70ab14a2dbe2f5f42cf17620f1773b04247c3614a3d371c9e794`).
- This proves the selected offline gate executes successfully for this SHA; it does not by itself resolve the reporter design concerns above or demonstrate fail-closed behavior under intentionally failed candidate suites.
- A full pytest diagnostic on the same SHA completed with 4,302 reported tests, 0 failures/errors, and 25 explicit skips. This broader diagnostic is separate from the nine-suite manifest gate.
- Required-check/branch-protection adoption remains unapproved and untested.


## Follow-on static review (2026-12-04)

- Candidate-run verifier tests expanded at commit `75b9097f77580c11acc3b40f140959f839824c9e` to reject skipped required steps, absent/wrong named job, and in-progress run status.
- Attestation verification review found a malformed-output acceptance gap: successful CLI exit plus a nonempty JSON array was previously enough, even if entries lacked documented verificationResult fields. The verifier now requires per-entry certificate, verified timestamp, and complete statement/subject/predicateType structures; corresponding malformed and incomplete-output tests were added.
- GitHub CLI documentation describes successful JSON output as containing attestation and verificationResult, including signature certificate, verified timestamps, and statement. This check is structural corroboration of the CLI's success, not a replacement for the CLI's cryptographic verification or signer identity flags.
- Latest code/test commits: `92a64964b4f8746c6ff3723fcf15bcc183776d24` and `b7fc0147d07bb8f8afe963e3e0ec36f66435b63a`. The GitHub run lookup has not returned fresh CI for these revisions. Changes remain unverified by Actions until exact-head workflow evidence exists.
- Remaining broader concern: workflow report/reporter reliability after early setup failures and explicit suite status reporting still need targeted design/test closure. No adoption or release claim.


## Latest-head CI observation (2026-12-04; SHA `117c3f1153387224b9e1faf8495766331d7648ac`)

PR workflow runs were fetched for the current PR head. At inspection time:

- Offline Candidate Gate [47290208773](https://github.com/GeraldDaquila/living-archive-backend/actions/runs/47290208773): in progress. Checkout/SHA pin, Python setup, dependency install, compile, registry validation, Guide composition QA, and HRN relational-return QA had passed; remaining suites, evidence report, attestation, and artifact upload had not yet concluded.
- Manifest validation [47290208690](https://github.com/GeraldDaquila/living-archive-backend/actions/runs/47290208690): success, including fail-closed contract tests.
- Provider health [47290208749](https://github.com/GeraldDaquila/living-archive-backend/actions/runs/47290208749): success.
- PostgreSQL schema contract [47290208729](https://github.com/GeraldDaquila/living-archive-backend/actions/runs/47290208729): success in isolated PostgreSQL container; this does not mean DB-backed pytest cases using TEST_DATABASE_URL were run.
- Candidate-local matched-pair contract [47290208678](https://github.com/GeraldDaquila/living-archive-backend/actions/runs/47290208678): success; optional matched-pair execution skipped.
- Objective-integrity pilot contract [47290208873](https://github.com/GeraldDaquila/living-archive-backend/actions/runs/47290208873): success; live provider capture skipped.
- v487 validation [47290208765](https://github.com/GeraldDaquila/living-archive-backend/actions/runs/47290208765), historical full-suite diagnostic [47290208737](https://github.com/GeraldDaquila/living-archive-backend/actions/runs/47290208737), and QA Consolidation [47290208774](https://github.com/GeraldDaquila/living-archive-backend/actions/runs/47290208774): still in progress at inspection.
- Mocked UI continuity [47290208712](https://github.com/GeraldDaquila/living-archive-backend/actions/runs/47290208712): failed. Its browser job attempted to load the public WordPress page and received HTTP 429 for the document; the test then could not mount its candidate loading interlude and exited with zero API requests. Source-contract and behavior checks earlier in the job passed. This is an external-site throttling/test-fixture dependency failure, not evidence of a live visitor API request. No retry or live acceptance was dispatched.

These are observed interim statuses, not a complete exact-head green result. Keep PR draft and candidate gate non-required until reporter/failure-path and external browser-fixture reliability are resolved.
