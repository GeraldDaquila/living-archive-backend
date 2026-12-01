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

## Pinecone operating boundary and no-mirroring rule

**Owner-confirmed operating context (2026-12-01):** Pinecone's normal free monthly allocation has proven adequate for ordinary production use. The November 2026 egress spike was caused by a one-time full-corpus mirroring task. That task is not to be repeated. This is an operational clarification from the owner, not a claim that Pinecone account telemetry was independently inspected.

### Binding rule: no routine corpus mirroring

1. Never repeat the November full-corpus mirroring task. No routine CI, QA, branch deployment, Render restart, recovery flow, scheduled job, visitor request, or ordinary maintenance process may trigger a full-corpus mirror.
2. Treat full-corpus enumeration, pagination, inventory, bulk fetch, export, copy, and rebuild as prohibited by default. Any exceptional corpus migration or targeted maintenance operation requires explicit owner authorization, a written scope, and bounded execution limits.
3. Preserve normal production Pinecone retrieval. Pinecone's free allocation is considered adequate for ordinary use; this is not a reason to remove Pinecone, degrade visitor retrieval, or impose new production query limits.
4. GitHub Actions is the default for deterministic unit, regression, snapshot, and local API QA. Such tests should use fixtures, the checked-in canonical snapshot, and fakes where possible; they must not run a corpus mirror.
5. A separately approved, bounded live read-only acceptance check may use Pinecone only when genuinely needed. It must not enumerate or mirror the corpus.
6. The `living-archive-pinecone-bypass-recovery-qa` Render service remains a QA-footprint migration candidate because its deterministic tests can run in GitHub Actions. This migration is for Render simplification, not Pinecone quota savings.

### Source-level safeguards to preserve

- `archive_crosslink.py` documents that production consumes the version-controlled canonical snapshot and that full-corpus inventory is offline tooling only for deliberate, approved corpus migration or targeted maintenance.
- Its `build_inventory` path performs namespace statistics, paginated vector listing, and metadata fetches. Keep that path out of runtime, scheduled jobs, and routine CI.
- `start_refresh(..., force=True)` is intended to remain disabled for routine runtime synchronization; retain its regression protection.
- The Pinecone-bypass Render service runs deterministic validation and regression before starting its server; migrate those assertions to GitHub without introducing any mirroring step.
- The existing `pinecone_retrieval_budget.py` wiring question is separate from quota adequacy. Do not introduce a production retrieval cap or alter normal visitor behavior merely because of the November one-time event. Any future budget-wrapper work must be justified by an independently observed production need and tested for behavior preservation.

### Verified GitHub parity and next reversible retirement candidates

- PR [#2415](https://github.com/GeraldDaquila/living-archive-backend/pull/2415) merged to `main` as `d46ca43b9769f8c5365cc77c01d1f9fb7da01135`. Its workflow run `46561627147` passed both `registry-and-static-qa` and `deterministic-safety`. The workflow now includes the Pinecone-bypass Render service's deterministic pytest suite, the General Guide composition QA, and HRN relational-return QA. This is a Render footprint consolidation, not a Pinecone quota intervention.
- `living-archive-pinecone-bypass-recovery-qa` (`srv-dbvkce40916s73bdu270`) remains active pending a reversible suspension decision. Dashboard: https://dashboard.render.com/web/srv-dbvkce40916s73bdu270. Its deterministic checks are now represented in GitHub Actions; do not change production Pinecone or visitor retrieval.
- The duplicate problem-boundary QA services `guide-problem-boundary-gold-star-qa2-20261120` (`srv-dbvve3ajnfac738i8uvg`) and `guide-problem-boundary-gold-star-qa-20261120` (`srv-dbvvbcnf3r2c7388nbd0`) have identical start commands and exact deterministic suite coverage in the consolidated workflow, including the local API acceptance script. Both are Free tier and auto-deploy from the same branch. They are strong reversible suspension candidates, subject to confirming no external consumer depends on either URL. Dashboards: https://dashboard.render.com/web/srv-dbvve3ajnfac738i8uvg and https://dashboard.render.com/web/srv-dbvvbcnf3r2c7388nbd0.
- Render suspension/deletion is not available through the connected Render actions. No service has been suspended or deleted by this workflow. Use dashboard suspension only after checking endpoint dependencies; retain the option to restore immediately.

### Current QA migration status

PR #2415 is merged and its required deterministic GitHub jobs passed. The Pinecone-bypass service is now parity-covered for its configured deterministic suite, and the duplicate problem-boundary services are the next strong retirement candidates. Continue to preserve production Primary, USE2 Mirror, normal Pinecone retrieval, and visitor routing.


## Follow-up branch-specific validation — 2026-12-01

The following branch-scoped Actions evidence was checked after the initial migration register update:

- Mini-USE candidate branch `fix/case-discovery-evidence-gate`: latest Mini-USE Validation run [38119463568](https://github.com/GeraldDaquila/mini-use-payhip/actions/runs/38119463568) succeeded; latest Stewardship Audit run [38119463715](https://github.com/GeraldDaquila/mini-use-payhip/actions/runs/38119463715) succeeded. Both ran on head `3781ee9d9d41b0f6dcfaa9e155527b01ffff195f`. This branch has successful branch-specific validation evidence.
- Mini-USE stewardship branch `stewardship-m0.9.68-audit`: latest observed Stewardship Audit run [35494935970](https://github.com/GeraldDaquila/mini-use-payhip/actions/runs/35494935970) succeeded on head `6bc79ae8972574b7e12f1fa0b323c4a98b95175b`. The branch listing did not establish a corresponding full Mini-USE Validation and case-discovery run on that same head. Keep its Render branch service active until those exact checks are evidenced.
- Backend Safety branch `safety/standalone-deterministic-20261109`: latest observed Standalone Deterministic Safety Validation run [42705253122](https://github.com/GeraldDaquila/living-archive-backend/actions/runs/42705253122) succeeded on head `0fad5a2525014f56fcf5d2230d00eb480b14c972`.

The paid Render service `living-archive-safety-primary-candidate` is configured to run `uvicorn main:app` from the Safety branch, rather than executing a test suite as its start command. Treat it as a running candidate application, not a disposable QA runner. The branch's deterministic validation passing does not by itself establish that the candidate application can be retired; retain it pending an explicit runtime/dependency decision.

The two problem-boundary Gold Star Render services were re-inspected in their owning workspace. Both remain active, Free tier, and have identical start commands and identical branch `fix/guide-problem-boundary-gold-star-20261120`. Their GitHub deterministic suite and local API acceptance passed in run `46556573003`; main-branch consolidated validation also completed successfully in run `46562139857`. They remain reversible suspension candidates only after confirming no external consumer depends on either service URL. No Render suspension/deletion capability is exposed by the connected management actions; no service was changed.

The Pinecone-bypass QA service remains active, Free tier, auto-deploy off. Its inspected start command includes the deterministic test set, registry validation, General Guide composition QA, and HRN relational-return QA now represented in the consolidated GitHub workflow. This is a Render QA-footprint candidate, not a Pinecone quota savings measure.

Current main-branch validation after the latest documentation and parity merges:
- QA Consolidation run `46562139857`: both `registry-and-static-qa` and `deterministic-safety` succeeded.
- v487 validation runs `46562139931` and `46562189341`: succeeded.
- Provider health regression run `46562189327`: succeeded.

No production Primary or USE2 Mirror service, production routing, Pinecone configuration, credentials, index, or visitor retrieval behavior was modified.
