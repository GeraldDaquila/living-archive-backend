# ALE Core Certification — CI Evidence Addendum

**Date:** 2026-12-06  
**Candidate revision:** `61d7d11f993bdf64099fa306abd3c353f2e0639a`  
**Scope:** GitHub Actions results observed for the certification-separation proposal branch. These are repository CI outcomes, not a live visitor study or production certification.

## Candidate branch workflow evidence

| Workflow | Run | Result | What it supports |
|---|---:|---|---|
| Provider health regression | 47604021093 | PASS | Provider health regression suite passed |
| Objective-integrity Gold Star matched-pair Provider Bank pilot | 47604021090 | PASS | Workflow's objective-integrity / contract checks passed; do not infer a live quota-consuming provider batch |
| Gold Star candidate-local matched-pair evaluation | 47604021063 | PASS | Candidate-local evaluation workflow passed; not a blinded human outcome study |
| Guide Woody Mocked UI Continuity Contract | 47604021046 | PASS | Mocked UI continuity contract passed; not browser acceptance on live primary/secondary |
| USE Offline Candidate Validation | 47604021084 | PASS | Offline candidate validation passed |
| v487 production validation | 47604021074 | PASS | Production-module compilation and listed regression steps passed; live Provider Bank smoke test explicitly SKIPPED |

## Claims supported and not supported

**Supported:** candidate branch has successful results for these named contract/regression workflows. The v487 validation includes provider quota-aware admission, health persistence, provider-exhaustion recovery, timeout, visitor-boundary, specialist-pipe, safety, and Gold Star selection/transfer regression steps.

**Not supported by these runs alone:** formal visitor-facing ALE Core Certification; full browser acceptance on primary and secondary; representative blind eight-dimension answer-quality sample; causal adaptive-learning improvement; durable prospective visitor improvement; live-provider performance under a fresh capture.

## Certification gate status

| Gate | Disposition | Evidence still required |
|---|---|---|
| Gold Star governance / authority boundaries | IMPLEMENTED; targeted tests pass | Fresh full registry audit not included here |
| Deterministic composition and bounded recovery | IMPLEMENTED; targeted tests pass | Integrated visitor route/outage matrix |
| Provider-health / quota / timeout regression | PASS on candidate workflows | Current live primary/secondary trace and bounded live smoke where authorized |
| Selection-to-composition-to-final-delivery attribution | Contracts and targeted tests exist | Representative current runtime trace coverage |
| First-response quality across supported paths | NOT YET VERIFIED | Actual outputs, provenance labels, blind review against existing eight-dimension standard |
| ALE Core Certification | NOT YET VERIFIED | Above integrated evidence package |
| Optional LLM causal enhancement | NOT YET VERIFIED; separate track | Preregistered matched held-out ON/OFF set and blind scoring |
| Durable visitor improvement | NOT YET VERIFIED | Later unseen/prospective cohort and visitor-relevant outcomes |

## Next bounded action

Construct a privacy-safe route matrix from existing supported test fixtures and route contracts; then capture or verify representative output evidence only through authorized existing primary/secondary pathways. Keep answer text out of diagnostic logs. Do not call provider APIs merely to turn a workflow green, change quotas, or deploy this documentation proposal.


## Latest proposal-branch CI refresh (commit `a22efbc2449c9a6972adb8429c5cc4c1f7194705`)

Observed on 2026-12-06 after the documentation addendum was committed:

| Workflow | Run | Result | Bound interpretation |
|---|---:|---|---|
| v487 production validation | 47604249258 | PASS | Job completed successfully; live Provider Bank smoke step skipped |
| Objective-integrity Gold Star matched-pair Provider Bank pilot | 47604249227 | PASS | Workflow success; not proof of fresh live provider capture or quota-consuming batch |
| Gold Star candidate-local matched-pair evaluation | 47604249226 | PASS | Candidate-local workflow; not blinded human quality review |
| USE Offline Candidate Validation | 47604249303 | PASS | Offline candidate validation only |
| Provider health regression | 47604249275 | PASS | Regression suite only |
| Guide Woody Mocked UI Continuity Contract | 47604249256 | PASS | Mocked continuity; not live browser acceptance on primary/secondary |

All six listed workflows completed successfully for the latest proposal revision. This refresh strengthens candidate CI evidence but does not close integrated route/outage coverage, representative blind quality sampling, live primary/secondary trace verification, optional LLM causal validation, or prospective durable-improvement gates. No production code, secrets, quotas, or Render services were changed by this CI refresh.


## CI refresh for addendum commit `4377b40bc3eea810af7d05bf263c370cbb6e31a6`

Observed on 2026-12-06 by querying GitHub Actions for the exact proposal-branch head commit:

| Workflow | Run | Result | Bound interpretation |
|---|---:|---|---|
| v487 production validation | 47604446829 | PASS | All listed compile/regression checks completed successfully; explicitly authorized live Provider Bank smoke test SKIPPED |
| Guide Woody Mocked UI Continuity Contract | 47604446875 | PASS | Controller contract and Playwright test against intercepted mock API passed; not live WordPress or primary/secondary browser acceptance |
| Objective-integrity Gold Star matched-pair Provider Bank pilot | 47604446801 | PASS | Workflow/contract success; not evidence of fresh live provider capture |
| Gold Star candidate-local matched-pair evaluation | 47604446803 | PASS | Candidate-local evaluation only; not blind human quality study |
| USE Offline Candidate Validation | 47604446815 | PASS | Offline validation only |
| Provider health regression | 47604446796 | PASS | Regression suite only |

All six named workflows have completed successfully for this exact commit. This is a candidate-branch CI status, not a merge, production deployment, live visitor acceptance, or formal ALE Core Certification. The mocked UI test used an intercepted mock API. The live Provider Bank smoke step was skipped. Integrated route/outage matrix, representative blind first-response quality review, current live primary/secondary trace coverage, optional LLM causal validation, and prospective durable-improvement evidence remain open gates.


## Main-branch WP3 paired capture — run 39 artifact review (2026-12-06)

Workflow [47598782053](https://github.com/GeraldDaquila/living-archive-backend/actions/runs/47598782053) completed successfully for main dispatch commit `17e60704ba8bc26ece1a119c88ec25f62babd204`. Its artifact was inspected directly; workflow completion is not a quality pass.

| Measure | Gerald's Workspace primary | USE2-Mirror secondary |
|---|---|---|
| Report runtime version/fingerprint | v489.315 / USE-v489.315-source-derived | v489.315 / USE-v489.315-source-derived |
| Runtime source SHA-256 | `6204e0919fcb87820c6fb82ea0e970d285cee28187ced2e4b35f7f1b5f2b9e88` | Same |
| Runtime identity deployment commit field | `c14e5ea476ea9597d414f70e9c0eb2db10ee7b49` (Gold Star release commit) | `17e60704ba8bc26ece1a119c88ec25f62babd204` (capture dispatch commit) |
| Deterministic case captures | 9/9 | 9/9 |
| Held-out policy-implementation case LLM capture | 1 | 1 |
| LLM-attributed provider probe | Yes, NVIDIA Nemotron 3.5 Lightning 30B A3B; HTTP 200; explicit LLM provenance and invocation ID | No; HTTP 200 final response classified as deterministic recovery; llm_invoked=false |
| Paired status contract | 1 paired fixture; offline evaluator reports review required, not semantic certification | Same |

**Interpretation / gate consequence:** the workflow establishes successful capture/report production and same runtime source SHA/version/fingerprint on the two residences, but it does **not** establish a matched primary-vs-mirror LLM output pair for the held-out query. The provider probe itself is discordant: primary returns attributable LLM output, mirror returns deterministic recovery. Only one held-out case is LLM captured on each report, and the contract evaluator marks the LLM case `review_required`; all nine deterministic cases require human review. The report sets `semantic_certification=false` and explicitly states the harness does not verify factual truth or replace blind human review.

**Action:** classify WP3 run 39 as useful route/provenance/identity evidence, not Gate 3 pass. Preserve the deterministic-vs-LLM divergence as a diagnostic finding. Before another capture, inspect the dispatch/capture eligibility and residence-specific provider path for why the mirror did not return attributable LLM output; do not change provider quotas or call this a quality win. Exact artifact: `gold-star-wp3-paired-capture-47598782053` (SHA-256 ZIP digest `2052829f092a0ba96ace405b176d18f808bd072371f2705516362df49a0109be`).
