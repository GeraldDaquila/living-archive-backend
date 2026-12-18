# Emergency Intelligence v0.1.3 — Registry Migration and Release Gate

**Audit date:** 2026-12-18  
**Disposition:** HOLD — no deployment or registry overwrite authorized.

## Live WordPress baseline (read-only inventory)

- Active EI plugin: `0.1.2`.
- Live registry: schema `0.1`, version `2026.11.10.004`, `signature_required=false`.
- Live registry contains 51 countries, 95 resources, and 59 verification records.
- The live verification records do not contain `resource_ids` mappings or `source_urls`.

The site currently has no installed/active Human Relational Navigator plugin. The release snapshot must therefore cover the active EI plugin only; an HRN directory must not be a hard prerequisite.

## Current repository `main` candidate

- EI plugin source: `0.1.3`.
- Registry: schema `0.2`, version `2026.11.09.001`, `signature_required=true`.
- Registry contains 5 countries, 10 resources, and 9 verification records.
- All 9 candidate verification records have explicit resource mappings and HTTPS source URLs.

## Blocking discrepancy

The repository candidate contains only 10 of the 95 live resources and 9 of the 59 live verification records. Deploying it as-is would remove 85 resource entries and 50 verification records.

The v0.2 validator requires every verification record to include:
- a non-empty `resource_ids` array mapping the record to one or more resources;
- valid HTTPS `source_urls`;
- valid verification dates and referential integrity.

All 59 live v0.1 verification records currently lack both required fields. The 50 additional records cannot be promoted as verified by inventing mappings or source URLs. Their evidence must be independently recovered and reviewed. Until then, they cannot be represented as provenance-complete v0.2 records.

## Required migration sequence

1. Capture a byte-verifiable snapshot of the live EI plugin tree and live registry outside the WordPress root.
2. Preserve the complete 95-resource / 59-verification live registry as the migration source; do not overwrite it with the 10-resource repository fixture.
3. Derive each record's exact `resource_ids` mapping by grouping the live resources on their existing `verification_id`; validate the one-to-many mapping and ensure no resource is orphaned or multiply misassigned.
4. Independently recover and verify HTTPS source URLs for each record. The source-name/evidence-type fields are not a substitute for a retrievable, resource-relevant HTTPS source.
5. Preserve the live registry's newer 2026.11.10.004 data and reconcile it into the v0.2 schema; do not regress to 2026.11.09.001.
6. Run the v0.2 registry validator against the complete migrated registry and prove all 95 resources are retained or explicitly retired with documented reasons.
7. Review the consequences of any resource that cannot yet satisfy the new provenance contract. Do not silently make it callable.
8. Obtain steward approval for the exact plugin and registry candidate.
9. Deploy only after the recovery snapshot, registry migration, isolated WordPress REST tests, and post-deploy checks pass.

## Snapshot tool scope

`scripts/ei-release-snapshot.php` is a CLI-only, read-only capture utility. It snapshots the EI plugin directory and registry, writes an immutable archive and SHA-256 manifest to a pre-created private directory outside the WordPress root, and refuses symlinks, credential-like content, and public-root output. It does not write to WordPress or modify the registry.

This tool has not been run against the live server in this audit. It is a candidate utility, not evidence that a backup already exists.

## Go / no-go

**NO-GO** until the complete live registry is reconciled into schema v0.2 with independently verified provenance, and the EI-only recovery snapshot has been executed and independently verified. No deployment, plugin activation change, registry upload, or remote update is authorized by this document.
