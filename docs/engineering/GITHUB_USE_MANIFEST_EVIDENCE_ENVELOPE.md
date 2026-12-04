# USE Manifest Evidence Envelope — Contract and Adoption Boundary

**PR:** #2596  
**Branch:** `engineering/github-use-release-control-foundation`  
**Scope:** Offline candidate evidence only

## Implemented in this iteration

- The manifest validator can select mandatory suite IDs for either the offline pilot or the full offline suite.
- Evidence envelope validation checks that the report and each mandatory suite record identify the exact expected 40-character candidate SHA.
- Every mandatory suite needs a record with status exactly `PASS`, a run identifier, and a completion timestamp.
- Missing records, non-PASS states (including skipped, pending, timeout, and failed), stale SHA, missing run IDs/timestamps, and unknown suite IDs are rejected.
- Unit tests exercise the pass path and fail-closed cases.

## Evidence envelope shape

```json
{
  "candidate_sha": "40-character candidate commit SHA",
  "results": {
    "suite-id-from-manifest": {
      "status": "PASS",
      "candidate_sha": "same 40-character SHA",
      "run_id": 12345,
      "completed_at": "2026-12-04T12:00:00Z"
    }
  }
}
```

## Important limitations

This is a structural and candidate-identity contract. It does **not** authenticate GitHub artifact provenance, prove that a listed command actually ran, or establish evidence freshness from GitHub's API. The current offline candidate gate still runs its curated pilot directly; it does not yet execute every full-suite manifest entry or automatically emit one evidence record per manifest suite. The envelope checker must not be described as a release gate until those integrations and artifact provenance checks exist.

Live provider, production visitor, Render, deployment, secret, and mutation workflows remain excluded. PR stays draft; no production changes.
