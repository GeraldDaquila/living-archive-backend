# Gold Star visitor evidence index

**Status:** Read-only QA capability; no runtime authority.  
**Canonical source:** `docs/qa/gold_standard_registry.json`  
**Optional evidence locators:** `docs/qa/gold_star_visitor_evidence_manifest.json`

## Purpose

Retrieve an approved Gold Star by its immutable `benchmark_id` without manually searching hundreds of records. The lookup returns the exact canonical query and approved response, stable SHA-256 fingerprints, registry provenance, and separately classified acceptance evidence.

The canonical registry remains authoritative. The evidence manifest adds locators; it does not duplicate or rewrite approved query/answer text, change Gold Star status, or grant runtime authority.

## Usage

```bash
# Exact immutable identity (preferred)
python scripts/qa/lookup_gold_star_evidence.py \
  --benchmark-id general-guide-example-2026-12-01 --json

# Exact normalized query lookup (returns original exact text)
python scripts/qa/lookup_gold_star_evidence.py --query "Exact visitor question"

# Discovery only; multiple results are explicitly reported as ambiguous
python scripts/qa/lookup_gold_star_evidence.py --contains "shared obligations"

# Browse every approved Gold Star ID with its exact question
python scripts/qa/lookup_gold_star_evidence.py --list-approved

# Export the full approved catalog as JSON
python scripts/qa/lookup_gold_star_evidence.py --list-approved --json

# Inventory and evidence gaps across every canonical record
python scripts/qa/lookup_gold_star_evidence.py --list-summary

# Pin output to a known Git revision
python scripts/qa/lookup_gold_star_evidence.py \
  --benchmark-id general-guide-example-2026-12-01 \
  --registry-revision "$GITHUB_SHA" --json
```

Exit codes: `0` successful lookup, `1` no match, `2` malformed or contradictory source data. A substring search can return multiple records; it never chooses one on the operator's behalf.

## Evidence dimensions

The tool reports each dimension independently:

| Dimension | Meaning | What does not prove it |
|---|---|---|
| `live_api_replay` | Exact query sent to a named deployed endpoint; response, request, deployment, commit and capture time retained | CI success, a fixture, a reconstruction |
| `deployed_primary_path` | The named application commit and deployment are verified on the primary visitor path | A workflow run or a mirror deployment |
| `browser_ui_observation` | A dated visitor-facing UI observation with screenshot hash and evidence reference | An API response alone |
| `user_approval` | Explicit user review/elevation evidence recorded in the canonical registry | Assistant rating or inferred approval |
| `registry_admission` | Record's actual canonical registry status | Candidate status or successful tests |

States are `VERIFIED`, `PARTIAL`, `MISSING`, and `NOT_APPLICABLE`. Missing is the default. `NOT_APPLICABLE` must be explicitly recorded. No evidence dimension can be inferred from another.

## Adding a live visitor evidence record

1. Start with the exact approved `benchmark_id`; do not use a display serial as the key.
2. Capture one exact query and its response using the existing explicit opt-in workflow or a reviewed capture procedure.
3. Preserve the exact question and answer in the canonical approved record. Do not replace them with paraphrases, reconstructed text, or synthetic test prompts.
4. Add an entry to `gold_star_visitor_evidence_manifest.json` under that exact ID. Include the immutable workflow/artifact or screenshot reference, capture timestamp, request ID, application commit, deployment ID, and response SHA-256 as applicable.
5. Mark only the evidence dimension actually demonstrated as `VERIFIED`. A live API replay does not prove browser rendering; a screenshot does not prove which provider generated the answer; neither substitutes for explicit user approval.
6. Run the lookup by ID and the registry validation workflow. Keep the manifest change in the same reviewed PR as the evidence artifact references.

Example shape (illustrative values only; never copy placeholder values into a real record):

```json
{
  "benchmark_id": "exact-canonical-benchmark-id",
  "live_api_replay": {
    "status": "VERIFIED",
    "captured_at_utc": "2026-12-01T00:00:00Z",
    "request_id": "opaque-request-id",
    "application_commit": "full-commit-sha",
    "deployment_id": "deployment-id",
    "response_sha256": "64-character-sha256",
    "evidence_refs": [
      "https://github.com/owner/repo/actions/runs/123456/artifacts/123456"
    ]
  }
}
```

## Privacy and authority

- Only index intentionally approved QA/Gold Star material and its evidence artifacts.
- Never store visitor names, account identifiers, session tokens, credentials, raw logs, or unrelated visitor traffic.
- The registry query/answer is exact approved benchmark content, not arbitrary production conversation history.
- A reconstructed response must be labelled as reconstruction and cannot satisfy historical live acceptance.
- The index is read-only and descriptive. It cannot approve, renumber, promote, select, or authorize a Gold Star.
- This first implementation is GitHub Actions/local QA only. It does not call Render, Pinecone, production APIs, or a database.

## Current limitation

Historical evidence that was never preserved or linked cannot be recreated by indexing. The tool will make that gap visible rather than manufacture a historical query, response, or acceptance result.
