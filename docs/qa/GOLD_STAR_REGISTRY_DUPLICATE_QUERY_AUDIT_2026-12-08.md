# Gold Star Registry Duplicate-Query Authority Triage — 2026-12-08

**Audit class:** Automated query-key collision inventory; not an approval or content-quality audit  
**Registry revision inspected:** `docs/qa/gold_star_registry.json` blob `8ad1e62fff4ed6a4d73de9c6748545f158aba02a`  
**Schema:** 1.1.0  
**Records:** 246  
**Outcome:** No duplicate benchmark IDs found. Query-key collisions exist and must be resolved by authority-aware classification before claiming registry-wide production readiness.

## Method and limits

Parsed the canonical registry JSON and grouped records by the literal `query` field. This pass checks key uniqueness and surfaces possible exact-query authority collisions. It does **not** determine which answer should serve at runtime, verify historical approval evidence, validate provenance, inspect doorway URLs, or certify each record. Missing query values are grouped separately as incomplete/non-query fixtures.

## Findings

### Missing query field/value (8 records)

These records have no literal query and should be excluded from canonical exact-query lookup, while remaining represented as non-serving fixtures, pending records, or recovery artifacts according to their status:

- `general-guide-calibration-question-set-2026-09-20` — recovered question set pending per-item approval
- `general-guide-fuzzy-fallback-replay-simulated-2026-10-22` — diagnostic fixture
- `general-guide-fuzzy-relevance-balanced-evaluation-2026-10-22` — evaluation fixture
- `general-guide-fuzzy-relevance-heldout-paraphrases-2026-10-22` — evaluation fixture
- `general-guide-fuzzy-relevance-independent-challenge-2026-10-22` — evaluation fixture
- `general-guide-fuzzy-relevance-simulated-question-battery-2026-10-22` — evaluation fixture
- `general-guide-gold-standard-sequence-gap-15-17-19` — source recovery needed
- `general-guide-responsibility-boundary-2026-10` — contract pending exact question and approval

### Literal query collisions (12 groups)

These are triage targets, not automatically registry defects. Several are intentionally paired with near-miss, regression, superseded, or successor records; exact authority and active serving eligibility need to be explicit and non-contradictory.

1. **Cross-scale orientation**
   - `general-guide-cross-scale-orientation-refined-gold-standard-2026-11-15` — approved, numbered 82, exact authority and active contributor
   - `gs-2026-11-13-03-cross-scale-orientation-canonical-continuation` — superseded Gold Star; its record still carries active/exact-authority flags. **Flag for contradictory metadata review.**

2. **Self-optimization limits**
   - `general-guide-developmental-stewardship-objective-integrity-2026-11-26` — approved successor
   - `general-guide-self-optimization-limits-development-near-miss-2026-11-26` — candidate/near miss

3. **Governance stability / participation / responsiveness**
   - `general-guide-governance-balance-consequence-aware-2026-11-24` — approved, inactive contributor
   - `general-guide-governance-balance-near-miss-2026-11-24` — diagnostic fixture
   - `general-guide-governance-balance-structural-candidate-2026-11-24` — approved, active contributor
   - Verify that one exact-query authority is selected and near-miss is excluded from serving.

4. **AI and human discernment**
   - `general-guide-human-discernment-ai-governance-2026-11-28` — approved, inactive contributor
   - `general-guide-human-discernment-ai-governance-doorway-refined-2026-11-28` — approved, inactive contributor
   - `general-guide-human-discernment-ai-support-near-miss-2026-11-28` — regression scenario
   - Multiple approved records share a question; verify runtime authority/selection policy.

5. **AI staffing-cost restructuring**
   - `general-guide-integrated-institutional-judgment-ai-staffing-gold-star-2026-11-13` — approved, active contributor
   - `gs-2026-11-17-ai-workforce-restructuring-successor-candidate` — approved, exact authority and active contributor
   - **Flag for potential two-authority collision:** both records marked active, with one exact authority.

6. **Nonprofit mission / staff burnout**
   - `general-guide-nonprofit-mission-care-operational-capacity-2026-11-28`
   - `general-guide-nonprofit-mission-care-operational-capacity-doorway-refined-2026-11-28`
   - `general-guide-nonprofit-mission-care-trust-centered-gold-star-2026-11-28`
   - All are approved standalone response-quality exemplars; currently marked inactive for exact authority. Confirm this intentionally prevents exact-query serving collision.

7. **Practical trust application**
   - `general-guide-practical-trust-application-2026-10-22` — frozen reference only
   - `general-guide-practical-trust-shadow-diagnostic-2026-10` — shadow diagnostic
   - Ensure reference/diagnostic records are not treated as answer authority.

8. **Public predictive systems**
   - `general-guide-public-predictive-systems-constitutional-human-stewardship-gold-star-2026-11-13` — approved, exact authority and active
   - `general-guide-public-predictive-systems-constitutional-human-stewardship-gold-star-successor-2026-11-17` — approved successor, exact authority but inactive
   - **Flag for contradictory authority flags:** two exact-authority records for one exact query, one inactive.

9. **Transparency and trust**
   - `general-guide-relational-synthesis-concept-pairs-2026-11-24` — approved, active contributor, not exact authority
   - `general-guide-relational-synthesis-transparency-trust-near-miss-2026-11-24` — regression scenario, inactive
   - Confirm intended structural-learning-only use.

10. **Retrieval outage and deterministic recovery**
   - `general-guide-retrieval-outage-deterministic-recovery-disclosure-gold-star-2026-11-18` — superseded, still carries exact-authority and active flags
   - `general-guide-retrieval-outage-deterministic-recovery-disclosure-gold-star-refined-2026-11-18` — approved, exact authority and active
   - **Flag for contradictory metadata review:** superseded record still marked active/exact authority.

11. **Systems map / false confidence**
   - `general-guide-systems-map-useful-false-confidence-gold-standard-2026-11-15` — approved, numbered 83, exact authority and active
   - `gs-2026-11-13-04-migrated-canonical-ledger` — approved legacy record, inactive and explicitly superseded by the current record
   - Verify supersession metadata remains consistent.

12. **Water boiling point**
   - `general-guide-water-boiling-point-failure-control-2026-10-24` — failure-control fixture
   - `general-guide-water-boiling-point-general-knowledge-gold-standard-2026-10-24` — approved, exact authority and active
   - Confirm fixture excluded from serving and exact canonical answer selected.

13. **Soul direction / urgency**
   - `general-guide-urgency-fear-ambition-soul-direction-2026-11-29` — approved, inactive standalone exemplar
   - `general-guide-urgency-fear-ambition-soul-direction-live-response-2026-11-29` — approved, inactive standalone exemplar
   - Confirm intentionally inactive and no exact-query authority assigned.

## Required remediation before registry-wide acceptance

1. Add or run a deterministic registry integrity validator that reports query collisions grouped by record ID, status, `exact_answer_authority`, `active_quality_contributor`, supersession, and runtime exact-query eligibility.
2. Enforce that each canonical exact query has at most one active exact-answer authority; superseded, diagnostic, candidate, and reference-only records cannot retain serving authority.
3. Resolve the flagged metadata inconsistencies (cross-scale superseded record; AI staffing query potential two active records; predictive systems duplicate exact-authority flags; retrieval-outage superseded record).
4. Keep legitimate multiple records for one query when their purpose is distinct (fixture, near miss, learning exemplar, historical version), but make that distinction machine-enforced.
5. Run registry validation, exact-query runtime lookup, deterministic provider-outage fallback, primary/mirror exact-answer parity, related-query transfer, and unrelated-query isolation after corrections.
6. Update the elevation checkpoint with a reviewed resolution ledger; do not convert structural status counts into production certification.

**Current release boundary:** post-merge live exact/related/unrelated E2E, v487 production validation, and provider-health regression pass on merge commit `c3b5c898a3cee7c59760b5c2a0a2185f0697871e`. Registry remains `RECOVERY_IN_PROGRESS`; this query-collision inventory adds concrete audit targets but does not close record-level authority review. Authorized live Provider Bank smoke was skipped.
