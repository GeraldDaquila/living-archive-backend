# Render QA to GitHub Actions Migration Register

**Updated:** 2026-12-01  
**Scope:** Move development, branch QA, regression, and pilot validation from persistent Render web services to ephemeral GitHub-hosted Actions runners. Keep production runtime on Render.

## Non-negotiable production boundary

Retain without modification:
- Primary `living-archive-backend` (Render `main` production service).
- USE2 Mirror `living-archive-backend-mirror` (recovery replica).
- Mini-USE `mini-use-payhip` on `main` until its operational role is separately confirmed.

This migration does not change production routing, DNS, secrets, environment variables, health checks, or deployment configuration.

## GitHub execution targets

### Living Archive backend

Repository: `GeraldDaquila/living-archive-backend`

Workflow: `.github/workflows/github-qa-consolidation.yml`

Current validated scope:
- Python compilation of application, Guide, and Gold Star modules.
- Gold Star registry validation.
- General Guide composition QA.
- Guide and registry regression suite, including the problem-boundary Gold Star suite.
- Deterministic local problem-boundary API acceptance.
- Deterministic Safety boundary QA and Safety regression suite.

Validation evidence on 2026-12-01:
- Baseline commit: `f0899f41b7ae9fa4baf0385cc5944008586f875e`
- Baseline workflow run: `46555647838`; both `registry-and-static-qa` and `deterministic-safety` succeeded.
- Expanded workflow run on PR #2409 head `1dc930db0bcc8b56ab8679919d7423d8bbfdcfd6`: run `46556573003`; both jobs succeeded. The registry/static job explicitly passed the problem-boundary Gold Star API acceptance and Guide/registry regression suite.
- PR #2409 merged to main as `3b7baed8c9dab19bc56377fbf2a55e54c97e22f4`.

Branch push filters now include `fix/**`, `feat/**`, `safety/**`, and `stewardship/**` in addition to `main` and `infra/**`.

This is a passing backend baseline and exact problem-boundary parity, not proof that every bespoke Render QA probe has been migrated or that every branch-specific workflow has independently run on its deployed Render branch.

### Mini-USE

Repository: `GeraldDaquila/mini-use-payhip`

Existing GitHub workflows provide the primary migration target:
- `.github/workflows/ci.yml`: syntax, full pytest regression, architecture validation.
- `.github/workflows/case-discovery-regression.yml`: public case discovery and navigation security.
- `.github/workflows/stewardship-audit.yml`: stewardship and landscape/voice audits.
- `.github/workflows/live-catalogue-institutional-responsibility-e2e.yml`: live, read-only visitor journey acceptance against the deployed Mini-USE production endpoint.
- `.github/workflows/production-smoke.yml`: live production smoke and visitor navigation contracts.

PR #118 merged to main as `93785cbaa8d74aa4a4ea35fbc840f652360277e0`. It enables CI and case-discovery push triggers on `fix/case-discovery-evidence-gate` and `stewardship-m0.9.68-audit`, as well as `main`.

Validation evidence on PR #118 head `a454ad9c10d012351ab7c91fa0044bbfe741d020`:
- Mini-USE Validation run `46556469172`: success, including complete pytest regression and architecture validation.
- Public case discovery regression run `46556469286`: success, including public case discovery and navigation security.

Important limitation: these runs validated the PR head, not independent pushes on the two deployed candidate/stewardship refs. The branch workflows are now enabled for future pushes, but the two Render branch services remain retirement-gated until branch-specific parity is evidenced. Live E2E and smoke checks are deliberately separate from local unit tests and should remain read-only, bounded, and non-mutating.

## Render service inventory and retirement gates

The following services were identified as non-production. Render service suspend/delete controls were not available through the connected management interface during this audit. Dashboard intervention is therefore required. Suspend first; delete only after an observation period and owner confirmation.

| Render service | Tier/state from inventory | GitHub replacement / gate | Dashboard action |
|---|---|---|---|
| `living-archive-safety-primary-candidate` | Paid 0.5 CPU / 512 MB; auto-deploy off | Backend deterministic Safety workflow passes; confirm no candidate-only acceptance dependency remains | Suspend first; highest cost priority |
| `living-archive-safety-staging` | Free; auto-deploy on | Backend deterministic Safety workflow; verify branch-specific differences | Suspend after parity confirmation |
| `mini-use-payhip-m01554-candidate` | Free; auto-deploy on | Mini-USE CI + case-discovery + relevant live E2E on candidate ref | Suspend after candidate-ref check |
| `mini-use-payhip-stewardship` | Free; auto-deploy on | Mini-USE CI + stewardship audit on stewardship ref | Suspend after stewardship-ref check |
| `guide-problem-boundary-gold-star-qa2-20261120` | Free; auto-deploy on | Backend Guide/registry regression; consolidated problem-boundary suite and local API acceptance passed in GitHub run `46556573003` | Candidate for reversible suspension; verify no other unique service behavior |
| `guide-problem-boundary-gold-star-qa-20261120` | Free; auto-deploy on | Same exact suite and local API acceptance as duplicate QA2 service; passed in GitHub run `46556573003` | Candidate for reversible suspension; duplicate of QA2 |
| `gold-star-lessons-shadow-qa` | Free; auto-deploy on | Backend Gold Star registry/Guide suites; confirm shadow-specific checks | Suspend after exact test parity |
| `gold-standard-exemplars-qa` | Free; auto-deploy on | Backend Gold Star registry/Guide suites; confirm exemplar-specific checks | Suspend after exact test parity |
| `oversoul-free-will-standalone-qa-20261120` | Free; not suspended | Identify exact start-command test coverage and add/confirm GitHub job | Suspend after parity |
| `stewardship-incomplete-knowledge-final-boundary-qa` | Free; already suspended | Keep suspended; retain GitHub regression coverage | No action |
| `stewardship-incomplete-knowledge-live-probe-20261120` | Free; live probe | Replace with bounded, read-only GitHub live acceptance; protect production endpoint | Do not suspend until live probe replacement passes |
| `stewardship-incomplete-knowledge-main-qa-20261120` | Free; not suspended | Identify exact test coverage and add/confirm GitHub job | Suspend after parity |
| `stewardship-incomplete-knowledge-qa-20261120` | Free; already suspended | Keep suspended; retain GitHub regression coverage | No action |
| `gold-star-power-responsibility-mainline-qa-20261120` | Free; already suspended | Keep suspended; retain GitHub regression coverage | No action |
| `gold-star-power-responsibility-registry-qa-20261120` | Free; not suspended | Backend registry/Guide suites; verify registry-only probe coverage | Suspend after parity |
| `guide-power-responsibility-standalone-qa-20261120` | Free; already suspended | Keep suspended; retain GitHub regression coverage | No action |
| `guide-doorway-selection-evidence-qa3-20261120` | Free; not suspended | Backend doorway-selection regression; verify QA3-specific cases | Suspend after parity |
| `guide-doorway-selection-evidence-qa2-20261120` | Free; already suspended | Keep suspended; retain GitHub regression coverage | No action |
| `guide-doorway-selection-evidence-qa-20261120` | Free; not suspended | Backend doorway-selection regression; verify QA-specific cases | Suspend after parity |
| `guide-epistemic-category-qa-20261120` | Free; not suspended | Backend epistemic category regression | Suspend after parity |
| `guide-meta-coverage-policy-qa-20261120` | Free; not suspended | Backend meta-coverage regression | Suspend after parity |
| `guide-epistemic-multiaxis-qa-20261120` | Free; not suspended | Verify multi-axis-specific assertions are included in GitHub suite | Suspend after parity |
| `living-archive-guide-evidence-qa` | Free; live WordPress evidence integration | Replace with explicit, read-only GitHub live integration; preserve credential hygiene and rate limits | Do not suspend until live integration passes |
| `living-archive-wordpress-evidence-qa-final` | Free; WordPress evidence integration | Map its exact assertions to GitHub live integration | Suspend after parity |
| `living-archive-wordpress-evidence-qa-verified` | Free; WordPress evidence integration | Map its exact assertions to GitHub live integration | Suspend after parity |
| `living-archive-wordpress-evidence-qa` | Free; WordPress evidence integration | Map its exact assertions to GitHub live integration | Suspend after parity |
| `living-archive-pinecone-bypass-recovery-qa` | Free; deterministic retrieval bypass | Run deterministic local/API recovery tests in GitHub; no production vector writes | Suspend after parity |
| `living-archive-gold-star-v2-qa` | Free; Gold Star QA | Confirm V2-specific assertions in GitHub Gold Star suites | Suspend after parity |
| `law-of-one-glossary-pr-qa` | Free; already suspended | Keep suspended; add PR-scoped GitHub checks if work resumes | No action |
| `guide-water-boiling-pr-qa` | Free; already suspended | Keep suspended; add PR-scoped GitHub checks if work resumes | No action |
| `guide-conceptual-recovery-qa` | Free; already suspended | Keep suspended; retain regression coverage | No action |
| `guide-factual-boundary-qa` | Free; already suspended | Keep suspended; retain regression coverage | No action |
| `living-archive-hrn-qa` | Free; not suspended | Verify HRN-specific acceptance tests and provider constraints in GitHub | Suspend after parity |

## Operating rules

1. GitHub Actions is the default for unit, regression, static, deterministic, branch, and pilot validation.
2. Render is reserved for actual production runtime and explicitly approved live integration needs.
3. Live WordPress, visitor, or external-provider probes must be read-only, bounded, rate-limited, and must not mutate production data.
4. Never move production secrets into source files or logs. Use GitHub Actions secrets/environments only when a live check genuinely requires them.
5. Do not retire a Render service solely because a similarly named GitHub workflow exists. Verify that its exact assertions and branch scope are covered.
6. Suspend before delete. Keep an inventory of suspended services and retain rollback information through the observation period.
7. Re-check Primary and Mirror health after any manual Render suspension. No production service is part of this retirement list.

## Dashboard intervention

Render dashboard service pages use the service IDs in the service inventory maintained in the infrastructure handoff. The first intervention candidate is the paid safety candidate. Free-tier services are cleanup/sprawl candidates; suspension may free account resources but should not be described as guaranteed paid-compute savings.

### Verified service details from 2026-12-01

- The two problem-boundary QA services are separate free-tier Render web services but have identical branch and test/start commands. The GitHub consolidated workflow now runs the same compile, registry validation, seven-test-file pytest suite, and deterministic local API acceptance. Their dashboards are [QA2](https://dashboard.render.com/web/srv-dbvve3ajnfac738i8uvg) and [QA](https://dashboard.render.com/web/srv-dbvvbcnf3r2c7388nbd0). They are the strongest current reversible-suspension candidates after owner confirmation that no external consumer relies on their URLs.
- Paid safety candidate dashboard: https://dashboard.render.com/web/srv-dc71g1lg1s2s73cp28rg. Its service is currently not suspended, paid 0.5 CPU / 512 MB, branch `safety/standalone-deterministic-20261109`, with auto-deploy off. The GitHub Safety job passes on the consolidation workflow; branch-specific execution is still a separate gate.
- Safety staging dashboard: https://dashboard.render.com/web/srv-dbp19pmtlv9c73f62asg. Currently not suspended, Free, branch `safety/standalone-deterministic-20261109`.
- Mini-USE candidate dashboard: https://dashboard.render.com/web/srv-db5jcg59fdbs73d3enfg. Currently not suspended, Free, branch `fix/case-discovery-evidence-gate`.
- Mini-USE stewardship dashboard: https://dashboard.render.com/web/srv-dann00n40ujc73cg0t60. Currently not suspended, Free, branch `stewardship-m0.9.68-audit`.
- The Mini-USE CI and case-discovery checks passed on the infrastructure PR head, but no run on either deployed branch has yet been evidenced. Keep both branch services active until that is verified.
- The WordPress evidence service `living-archive-guide-evidence-qa` executes `RUN_WORDPRESS_LIVE_INTEGRATION=1` tests before its local API smoke. The incomplete-knowledge live probe POSTs a read-only query to Primary `/api/query`. Both are integration probes, not interchangeable with local deterministic tests; preserve them until equivalent bounded GitHub live acceptance passes.

No Render service was suspended or deleted as part of this work. The connected Render interface exposes inspection but not a suspend/delete action.

## Pinecone quota and support-service migration audit

**Audit date:** 2026-12-01  
**User-reported allocation event:** Pinecone's free monthly egress allocation was exhausted during November and replenished on December 1. This is recorded as owner-provided operational context; the connected tools do not expose the Pinecone console, billing, usage, or quota telemetry, so the reset and remaining balance have not been independently verified here.

### Separate the two cost surfaces

- **Render:** persistent QA web services consume Render service capacity even when their only purpose is to run tests before starting a Uvicorn server. Those tests can generally move to ephemeral GitHub-hosted Actions runners.
- **Pinecone:** GitHub Actions does not replace the managed vector database. Moving test execution to GitHub reduces Render QA footprint, but it does not automatically reduce production Pinecone reads, writes, storage, or egress.
- **GitHub-hosted QA:** deterministic unit, regression, snapshot, and local API tests should use fixtures, a checked-in canonical snapshot, and explicit retrieval-bypass modes. They should not receive production Pinecone credentials unless a separately approved live integration test demonstrably requires them.

### What the current source establishes

1. `use_core.py` constructs the Pinecone client and index from `PINECONE_API_KEY` and `PINECONE_INDEX_NAME` (default index name `living-archive`). Pinecone remains a production runtime dependency; it is not being removed or relocated by this QA migration.
2. `archive_crosslink.py` explicitly states that Pinecone is a shared retrieval service, not a synchronization mechanism. Its runtime `start_refresh(..., force=True)` path unconditionally returns false and logs `runtime_pinecone_sync_disabled=true` / `canonical_shared_index_no_monthly_sync`. Full-corpus inventory is documented as offline maintenance only.
3. The canonical Archive Crosslink snapshot is stored in the backend repository and loaded from the version-controlled raw GitHub URL. The temporary bypass documentation identifies the snapshot as 2,026 canonical assets and explicitly says it supports discovery/navigation, not full-text substantiation.
4. The bypass note says the temporary Pinecone retrieval bypass expires at 2026-12-01 00:00 UTC, after which Pinecone retrieval becomes eligible again without redeployment. That is a source-documented expiry, not proof that Pinecone quota or index health was independently checked on reset.
5. `test_pinecone_no_routine_sync.py` protects the no-routine-sync boundary even when a forced refresh is requested.
6. The repository contains `pinecone_retrieval_budget.py`, which defines a request-scoped candidate budget, a per-query top-k cap, and a monthly-egress circuit-breaker implementation. However, the inspected production index construction in `use_core.py` creates `pc.Index(...)` directly; this audit has not established that the budget wrapper is installed around that production index. Do not treat that module's presence as proof that its protections are active in production. Verify wiring and tests before relying on it.

### Render support service: Pinecone bypass recovery QA

- Service: `living-archive-pinecone-bypass-recovery-qa`
- Render ID: `srv-dbvkce40916s73bdu270`
- Dashboard: https://dashboard.render.com/web/srv-dbvkce40916s73bdu270
- Workspace: Standalone QA (`tea-dbbbjqu7bikc73fv278g`)
- State at inspection: not suspended; Free plan; auto-deploy off.
- Branch: `fix/guide-pinecone-bypass-wordpress-evidence-recovery-2026-11-20`.
- Its configured start command runs Gold Star registry validation, a shared deterministic pytest suite, General Guide composition QA, HRN relational-return QA, and then starts Uvicorn. The command does not show a live Pinecone query, vector upsert, delete, or index inventory operation.
- The same broad regression command appears on the three WordPress-evidence QA services. Those three and the Pinecone-bypass recovery service are therefore candidates for consolidation into one or more GitHub workflows, after their exact assertions and any service-specific live integration requirements are separated.

**Disposition:** strong candidate for reversible Render suspension once GitHub has run the exact tests and QA scripts from this service's configured start command on the relevant commit/branch. Do not suspend the distinct live WordPress integration service merely because this deterministic bypass QA service is migrated.

### Pinecone cost-protection plan

1. Keep Primary and Mirror connected to the production Pinecone index as currently configured; do not change credentials, index name, dimension, namespace, or retrieval routing in this migration.
2. Move deterministic Pinecone-bypass and retrieval-contract tests to GitHub Actions. Use fakes, fixtures, and the canonical snapshot; assert that tests do not call Pinecone. No production Pinecone key should be needed for these jobs.
3. Keep any real-Pinecone acceptance as a separate, opt-in, read-only, low-volume workflow. If required, use a dedicated least-privilege credential and explicit query/egress budget; never run full-index list/fetch, inventory, upsert, delete, or rebuild from routine CI.
4. Keep full-corpus inventory and deliberate index maintenance as manually approved offline jobs with explicit record-count, page-count, wall-clock, and egress ceilings. The existing `archive_crosslink.py` inventory path is bounded to 50,000 vectors and a 600-second wall-clock budget, but it still enumerates/fetches the corpus and must not run as routine QA.
5. Inspect Pinecone's December usage dashboard directly before scheduling any live acceptance. Record the plan's monthly egress allowance, usage-to-date, remaining allowance, index dimensions, vector count, and namespace counts. The current connector set did not provide these account-level values.
6. Verify the request-budget wrapper is actually wired into the live index and has automated tests before treating its 64-candidate request budget, 32-per-query cap, or monthly circuit breaker as production safeguards.

### Retirement gate and cost interpretation

The Pinecone-bypass recovery Render service is a Render-footprint candidate, not a Pinecone-consumption driver based on its inspected command. Moving it to GitHub can reduce persistent Render QA services, but any Pinecone savings must come from eliminating routine live vector calls, avoiding corpus enumeration, and bounding necessary live retrieval. No Pinecone billing or usage reduction is claimed by this audit.
