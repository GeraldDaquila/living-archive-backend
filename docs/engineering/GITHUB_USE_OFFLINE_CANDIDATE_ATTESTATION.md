# USE Offline Candidate Artifact Attestation

**Workflow:** `.github/workflows/use-offline-candidate-gate.yml`  
**Verifier:** `scripts/verify_use_offline_candidate_attestations.py`  
**Scope:** GitHub-signed provenance for the complete offline candidate evidence set

## Attestation flow

The offline QA job checks out the exact candidate SHA with persisted checkout credentials disabled, executes the selected offline checks and manifest suites, and uploads four evidence inputs: `report.json`, `report.md`, `full-suite-report.json`, and a copy of the source-controlled suite manifest as `manifest.v1.json`.

A distinct downstream attestation job downloads only that artifact. It does not check out the candidate repository or execute candidate-supplied scripts. Its inline validator parses the downloaded files strictly as JSON data and checks:

- summary candidate SHA, workflow run ID, upstream job outcome and offline/readiness boundary;
- manifest schema version and unique suite inventory;
- detailed-report candidate SHA and run ID;
- exact equality between reported suite IDs and the manifest's mandatory full-offline suite IDs;
- PASS status, completion time, and PASS/exit-zero evidence for every recorded command;
- `release_readiness: NOT_ESTABLISHED` and `live_services_touched: false`.

Only after these checks pass does the downstream job attest all three reports and the exact manifest copy. The manifest attestation makes the inventory used for validation independently traceable.

## Meaning of successful verification

A successful result establishes cryptographic artifact digest and repository/signer-workflow identity for the reports and manifest, together with structural validation of candidate/run identity and mandatory suite outcomes.

It does not independently prove the semantic correctness of test assertions, audit the complete workflow portfolio, or certify live release readiness. The records are authenticated evidence of what the workflow reported, not a mathematical proof that every test assertion is correct.

The verifier deliberately preserves these limits:
- workflow execution semantics independently audited: false;
- test assertion correctness proven: false;
- candidate release readiness certified: false.

The candidate gate remains offline-only. No provider credentials, live URLs, visitor requests, Render operations, deploy permissions, or production secrets are introduced.


## Independent completed-run verification

The run verifier is a post-completion check. Do not invoke it from inside the candidate-gate run that it is inspecting: it requires the candidate and attestation jobs to have reached terminal success, and the attestation job depends on completion of the candidate job.

After the workflow has completed, invoke it with the exact run ID and PR identity:

```bash
python scripts/verify_use_offline_candidate_run.py \
  --run-id <workflow-run-id> \
  --candidate-sha <exact-pr-head-sha> \
  --expected-head-branch <pr-source-branch> \
  --expected-pr-number <pull-request-number> \
  --expected-base-branch <pr-target-branch>
```

The candidate-gate job tests the verifier's contract using deterministic fixtures. The post-completion invocation independently checks GitHub's recorded run, PR association, jobs, and named steps.
