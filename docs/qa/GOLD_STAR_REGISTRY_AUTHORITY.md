# Gold Star registry authority — canonical pointer

**Effective 2027-01-01. This file resolves naming ambiguity.**

## Sole source of truth

`docs/qa/gold_standard_registry.json` is the **only canonical Gold Star registry** for current record membership, approval state, runtime-transfer flags, numbering, and inventory counts.

Derive counts from its `records` array with `gold_star_inventory.py` and/or `scripts/qa/report_gold_standard_registry.py`. Do not trust copied totals in Markdown, historical reports, branch names, candidate files, or legacy JSON.

## Superseded and non-authoritative artifacts

| Artifact | Status | Permitted use |
|---|---|---|
| `docs/qa/gold_star_registry.json` | **SUPERSEDED — LEGACY / NON-AUTHORITATIVE** | Historical recovery and provenance only. Do not count it, admit records from it, or treat its `records` as current. Preserve unchanged where historical integrity checks depend on its original bytes. |
| `docs/qa/GOLD_STANDARD_REGISTRY.md` | **SUPERSEDED — HISTORICAL COMPANION** | Narrative/provenance reference only. Embedded counts are dated snapshots, not current totals. |
| `docs/qa/GOLD_STAR_INVENTORY_RECONCILIATION_2026-12-01.md` | **HISTORICAL RECONCILIATION** | Its authority rule correctly points to the canonical JSON, but all dated counts in it are historical snapshots. |
| `docs/qa/gold_star_candidate_batches_2027-01-01.json` | **CANDIDATE INVENTORY ONLY** | Tracks candidate submissions; it does not create canonical records or admission authority. |

## Required procedure before any registry count or mutation

1. Read `docs/qa/gold_standard_registry.json` from the target commit/branch first.
2. Derive all totals from `records`; do not copy `integrity_audit`, `audit`, or historical prose counts without checking them against record-level derivation.
3. Check benchmark-ID uniqueness and reconcile qualitative-review and transferability-map membership using the inventory tooling.
4. Before adding a candidate, search the canonical registry by benchmark ID and normalized question/family. Reuse an existing record where it already represents the item; never create a new ID merely because a differently named legacy file was inspected.
5. Treat candidate inventories and evidence packages as non-authoritative until a record is admitted to the canonical JSON through the established workflow.
6. In every report, state the canonical file path, target commit SHA, and derived counts.

## Verified baseline at adoption

At main revision `95a5150fc6ec4a6b6f95a779468839928676a34b` (2027-01-01):

- 300 canonical records
- 258 approved Gold Stars
- 150 active runtime contributors
- 108 approved non-runtime records
- 40 assigned display serials; highest assigned serial #95
- 0 duplicate benchmark IDs

These are a dated baseline, not permanent constants. Recompute them from the canonical file for every future report.
