# USE Offline Candidate Artifact Attestation

**Workflow:** `.github/workflows/use-offline-candidate-gate.yml`  
**Verifier:** `scripts/verify_use_offline_candidate_attestations.py`  
**Scope:** GitHub-signed provenance for the offline candidate report only

## Attestation flow

The offline candidate job requests only the additional GitHub OIDC/attestation permissions needed by `actions/attest@v4`: `id-token: write` and `attestations: write`. It checks out the exact candidate SHA with persisted checkout credentials disabled, writes the Markdown/JSON report, attests both report files, then uploads them.

The verifier calls `gh attestation verify` with the repository and exact signer workflow pinned. It rejects missing artifacts, command failures, malformed verifier output, and empty verification results.

## Meaning of a successful verification

A successful result establishes the cryptographic digest and the repository/signer-workflow identity for the two report files. It is a limited artifact-provenance statement. It does not by itself prove that the workflow source is safe, that individual suite commands executed, that a PASS value is true, or that a deployment/live service is ready. Those assertions remain bounded by review of the workflow and its execution semantics.

The verifier deliberately reports:
- workflow execution semantics independently audited: false
- suite command execution independently proven: false
- candidate release readiness certified: false

The candidate gate remains offline-only. No provider credentials, live URLs, visitor requests, Render operations, deploy permissions, or production secrets are introduced. The manifest envelope validator remains a separate structural check.
