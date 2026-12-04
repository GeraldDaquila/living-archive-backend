# USE Offline Candidate Artifact Attestation

**Workflow:** `.github/workflows/use-offline-candidate-gate.yml`  
**Verifier:** `scripts/verify_use_offline_candidate_attestations.py`  
**Scope:** GitHub-signed provenance for the complete offline candidate evidence set

## Attestation flow

The offline QA job checks out the exact candidate SHA with persisted checkout credentials disabled, executes the selected offline checks and manifest suites, and uploads three evidence files: `report.json`, `report.md`, and `full-suite-report.json`.

A distinct downstream attestation job downloads only that artifact. It validates the summary against the expected candidate SHA, workflow run ID and upstream job outcome. It validates the detailed report against the source-controlled manifest, exact candidate SHA, exact workflow run ID, mandatory full-offline suite inventory, suite and command PASS outcomes, and the explicit offline-only / `NOT_ESTABLISHED` release-readiness boundary. It then attests all three report files with GitHub provenance.

The downstream job does not check out or execute candidate code. Its permissions are limited to contents read and the GitHub OIDC/attestation permissions needed to attest the downloaded report.

## Meaning of successful verification

A successful result establishes cryptographic artifact digest and repository/signer-workflow identity for all three report files, together with structural validation of candidate/run identity and mandatory suite outcomes.

It does not independently prove the semantic correctness of test assertions, audit the complete workflow portfolio, or certify live release readiness.

The verifier reports:
- workflow execution semantics independently audited: false
- test assertion correctness proven: false
- candidate release readiness certified: false

The candidate gate remains offline-only. No provider credentials, live URLs, visitor requests, Render operations, deploy permissions, or production secrets are introduced.
