# Gold Star Inventory Reporting Policy

## Canonical source and revision lock

The only authority for live inventory counts is `docs/qa/gold_standard_registry.json` on an identified Git commit. Counts quoted in chats, PR descriptions, dashboards, release notes, historical audit fields, or manually maintained tables are not authoritative.

Every report must identify registry Git revision, registry file SHA-256, generated timestamp, report schema/script version, and application/runtime identity when making a runtime claim. If the registry revision is absent, call counts unpinned and do not claim they represent production.

## Required distinctions

- **Registry records:** every record in `records`, regardless of status.
- **Approved Gold Stars:** records whose status is `USER_APPROVED_GOLD_STANDARD`.
- **Runtime-active contributors:** approved records with `runtime_transfer is true`.
- **Response-quality exemplars:** approved records whose `gold_star_capabilities.generation_class` is `user_approved_response_quality_exemplar`. This is a descriptive class; do not add it to active contributors as though categories were disjoint.
- **Standalone exemplars:** exemplars explicitly marked `standalone_response_quality_exemplar is true`.
- **Pending approval evidence:** records with the exact pending-evidence status; excluded from approved totals.
- **Qualitative review entries:** records in the separate review ledger. This is a linked cohort, not an inventory subtotal.

Never use arithmetic such as active + exemplar = approved total unless a script proves the sets are disjoint and all other approved classes are accounted for. State when categories overlap or are subsets.

## Reporting protocol

1. Run `python scripts/validate_gold_star_registry.py`.
2. Generate the report with `python scripts/qa/report_gold_standard_registry.py --application-commit <SHA> --runtime-identity <identity>`.
3. Cite the exact report artifact and registry revision; do not transcribe a remembered count.
4. When asked for a current count, retrieve the current report or recalculate from canonical records first.
5. Any fixed inventory number in documentation is a dated historical snapshot and must be labeled as such. Do not silently update or treat it as live.

## CI guardrail

The registry validation workflow generates and uploads a machine-derived inventory report for relevant PRs and pushes. Its GitHub Actions job summary should expose derived counts, registry revision, and registry SHA-256, making the output auditable and preventing prose totals detached from source data.
