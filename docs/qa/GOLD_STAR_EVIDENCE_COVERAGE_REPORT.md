# Gold Star evidence coverage report

The registry-wide report is read-only and has no runtime or Gold Star authority. It counts only explicit manifest evidence states for records admitted as `USER_APPROVED_GOLD_STANDARD`; missing dimensions stay `MISSING`. It never copies canonical answer text or visitor traffic.

Run from the repository root:

```bash
python scripts/qa/gold_star_evidence_coverage_report.py
python scripts/qa/gold_star_evidence_coverage_report.py --json
```

Optional source paths can be supplied for isolated validation:

```bash
python scripts/qa/gold_star_evidence_coverage_report.py \
  --registry path/to/registry.json \
  --manifest path/to/manifest.json --json
```

The JSON output includes overall counts and grouped coverage for each subsystem and reasoning family. For each live evidence dimension it distinguishes `VERIFIED`, `PARTIAL`, `MISSING`, and `NOT_APPLICABLE`. These are indexed labels, not an independent re-validation of referenced artifacts; the report does not check URLs, signatures, live endpoint behavior, or deployment state.

The report fails closed on duplicate canonical IDs, duplicate manifest IDs, unknown manifest IDs, malformed arrays, and invalid dimension status values. It does not infer user approval from registry admission alone, nor infer live replay from a deployed-path or browser observation.
