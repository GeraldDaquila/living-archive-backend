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
- Guide and registry regression suite.
- Deterministic Safety boundary QA and Safety regression suite.

Validation evidence on 2026-12-01:
- Commit: `f0899f41b7ae9fa4baf0385cc5944008586f875e`
- Workflow run: `46555647838`
- `registry-and-static-qa`: success.
- `deterministic-safety`: success.

This is a passing baseline, not proof that every bespoke Render QA probe has been migrated.

### Mini-USE

Repository: `GeraldDaquila/mini-use-payhip`

Existing GitHub workflows already provide the primary migration target:
- `.github/workflows/ci.yml`: syntax, full pytest regression, architecture validation.
- `.github/workflows/case-discovery-regression.yml`: public case discovery and navigation security.
- `.github/workflows/stewardship-audit.yml`: stewardship and landscape/voice audits.
- `.github/workflows/live-catalogue-institutional-responsibility-e2e.yml`: live, read-only visitor journey acceptance against the deployed Mini-USE production endpoint.
- `.github/workflows/production-smoke.yml`: live production smoke and visitor navigation contracts.

Do not suspend the Mini-USE branch services until branch-specific checks are confirmed to run on the intended candidate/stewardship refs. Live E2E and smoke checks are deliberately separate from local unit tests and should remain read-only, bounded, and non-mutating.

## Render service inventory and retirement gates

The following services were identified as non-production. Render service suspend/delete controls were not available through the connected management interface during this audit. Dashboard intervention is therefore required. Suspend first; delete only after an observation period and owner confirmation.

| Render service | Tier/state from inventory | GitHub replacement / gate | Dashboard action |
|---|---|---|---|
| `living-archive-safety-primary-candidate` | Paid 0.5 CPU / 512 MB; auto-deploy off | Backend deterministic Safety workflow passes; confirm no candidate-only acceptance dependency remains | Suspend first; highest cost priority |
| `living-archive-safety-staging` | Free; auto-deploy on | Backend deterministic Safety workflow; verify branch-specific differences | Suspend after parity confirmation |
| `mini-use-payhip-m01554-candidate` | Free; auto-deploy on | Mini-USE CI + case-discovery + relevant live E2E on candidate ref | Suspend after candidate-ref check |
| `mini-use-payhip-stewardship` | Free; auto-deploy on | Mini-USE CI + stewardship audit on stewardship ref | Suspend after stewardship-ref check |
| `guide-problem-boundary-gold-star-qa2-20261120` | Free; auto-deploy on | Backend Guide/registry regression; consolidate duplicate problem-boundary suite | Suspend after exact test parity |
| `guide-problem-boundary-gold-star-qa-20261120` | Free; auto-deploy on | Backend Guide/registry regression; consolidate duplicate problem-boundary suite | Suspend after exact test parity |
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
