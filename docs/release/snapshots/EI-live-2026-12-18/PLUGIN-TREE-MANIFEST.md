# EI v0.1.2 complete live plugin-tree snapshot

- Capture date: 2026-12-18 UTC
- Capture mechanism: Cowboy MCP read-only directory inventory and file reads
- WordPress source root: `wp-content/plugins/living-archive-emergency-intelligence/`
- GitHub archive root: `docs/release/snapshots/EI-live-2026-12-18/plugin-tree/`
- Live plugin version: `0.1.2`
- Live registry version: `2026.11.10.004`
- Database checkpoint: #25, created 2026-12-18 02:05:17, 164 tables, 134,707,957 bytes

## Captured inventory

The complete 14-file plugin tree was captured. Every file was read through Cowboy MCP and written to GitHub; each write was fetched back and compared exactly with the retrieved source text.

| Source-relative path | Source-reported bytes | Last modified (UTC) |
|---|---:|---|
| `data/emergency-registry.json` | 118,611 | 2026-11-10 01:42:03 |
| `includes/class-lai-ei-location-resolver.php` | 4,410 | 2026-09-29 07:16:36 |
| `includes/class-lai-ei-registry.php` | 8,649 | 2026-11-10 01:44:43 |
| `includes/class-lai-ei-engine.php` | 1,021 | 2026-09-29 07:16:36 |
| `includes/class-lai-ei-admin.php` | 7,116 | 2026-11-10 02:04:57 |
| `includes/class-lai-ei-api.php` | 4,090 | 2026-11-10 03:24:06 |
| `includes/class-lai-ei-update-manager.php` | 6,134 | 2026-09-29 07:16:36 |
| `includes/class-lai-ei-presenter.php` | 3,037 | 2026-09-29 07:16:36 |
| `includes/class-lai-ei-resource-selector.php` | 3,662 | 2026-11-10 01:52:03 |
| `includes/class-lai-ei-health-check.php` | 3,136 | 2026-11-10 02:05:17 |
| `living-archive-emergency-intelligence.php` | 1,952 | 2026-11-10 02:04:38 |
| `tests/QA-REPORT.txt` | 1,637 | 2026-09-29 07:16:36 |
| `tests/emergency-tests.json` | 11,101 | 2026-11-10 01:52:13 |
| `readme.txt` | 1,042 | 2026-09-29 07:16:36 |

## Integrity and scope

- Exact GitHub read-back comparison: 14/14 files passed.
- Registry was separately captured at the snapshot root and mirrored under `plugin-tree/data/` to preserve the original directory layout.
- Source-reported file sizes are retained above. A few text files contain multi-byte Unicode characters, so character counts differ from byte counts; this does not affect the exact text read-back comparisons.
- This is an archival copy of the live v0.1.2 plugin, not a v0.1.3 migration or deployment package.
- No live WordPress files, database options, registry contents, plugin activation states, or update settings were changed.
