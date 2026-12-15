# Gold Star Canonical / Secondary Registry Reconciliation Audit — 2026-12-15

## Authority and scope

- **Authoritative additive ledger:** `docs/qa/gold_standard_registry.json`
- **Secondary historical/evidence inventory:** `docs/qa/gold_star_registry.json`
- This audit compares records by stable `benchmark_id`. It does not transfer approval, authority, serial, runtime capability, evidence, or provenance.

## Snapshot

| Measure | Canonical | Secondary |
|---|---:|---:|
| Records | 289 | 259 |
| Approved status | 247 | 217 |
| Shared IDs | 245 | 245 |

- Canonical-only records: **44**
- Secondary-only records: **14**
- Canonical approved IDs missing from secondary: **42**
- Secondary approved IDs missing from canonical: **13**

## Secondary-approved IDs absent from canonical

- `general-guide-accountability-developmental-vs-punitive-2026-12-14`
- `general-guide-constitutional-reasoning-institutional-resilience-2026-12-08`
- `general-guide-constitutional-reasoning-institutional-resilience-live-review-v2-2026-12-10`
- `general-guide-constitutional-reference-purpose-2026-12-07`
- `general-guide-fear-identity-belonging-status-judgment-gold-standard-2026-12-10`
- `general-guide-institutional-legitimacy-recovery-trust-2026-12-08`
- `general-guide-institutional-purpose-drift-structural-recovery-2026-12-07`
- `general-guide-integration-cognitive-emotional-ethical-spiritual-gold-standard-2026-12-11`
- `general-guide-leader-dissent-systemic-blindspot-2026-12-07`
- `general-guide-personal-healing-institutional-cultural-change-live-response-gold-star-2026-12-15`
- `general-guide-personal-insight-behavioral-change-2026-12-08`
- `general-guide-stewardship-centered-operating-model-2026-12-07`
- `general-guide-urgency-fear-ambition-soul-direction-response-v3-2026-12-13`

## Canonical-approved IDs absent from secondary

- `general-guide-accountability-humility-reciprocal-reinforcement-candidate-2026-12-03`
- `general-guide-archive-fragmentation-relational-synthesis-gold-star-2026-12-07`
- `general-guide-archive-is-living-meaning-2026-12-02`
- `general-guide-autonomy-dependence-mature-interdependence-gold-star-2026-12-15`
- `general-guide-benchmark-domain-sample-reporting-2026-12-02`
- `general-guide-candidate-lesson-transfer-failure-guidance-2026-12-02`
- `general-guide-coherence-environments-media-people-practices-2026-12-02`
- `general-guide-common-signs-system-wrong-purpose-2026-12-07`
- `general-guide-conversational-continuity-source-revalidation-2026-12-02`
- `general-guide-coordination-versus-coercion-2026-12-07`
- `general-guide-decentralization-stewardship-accountability-gold-star-2026-12-07`
- `general-guide-delays-distort-decision-making-2026-12-06`
- `general-guide-diagnosis-four-problem-types-successor-v3-2026-12-07`
- `general-guide-efficiency-undermines-stewardship-2026-12-02`
- `general-guide-gold-star-registry-coverage-method-2026-12-02`
- `general-guide-grief-new-phase-integrity-2026-12-02`
- `general-guide-human-discernment-preservation-2026-12-02`
- `general-guide-inner-mission-pattern-discernment-2026-12-02`
- `general-guide-inner-tension-compassionate-action-2026-12-02`
- `general-guide-institutions-long-term-responsibility-short-term-politics-2026-12-07`
- `general-guide-knowledge-stewardship-2026-12-02`
- `general-guide-map-framework-witness-essay-practical-guide-2026-12-02`
- `general-guide-measurement-improve-damage-system-2026-12-06`
- `general-guide-mental-models-institutional-outcomes-2026-12-06`
- `general-guide-multi-asset-synthesis-navigation-candidate-2026-11-30`
- `general-guide-narrative-sensemaking-gold-star-candidate-2026-12-07`
- `general-guide-organizational-incentives-character-successor-2026-12-07`
- `general-guide-organizational-systems-reward-truth-telling-2026-12-07`
- `general-guide-planetary-anchoring-local-action-2026-12-02`
- `general-guide-reasoning-family-classification-2026-12-01`
- `general-guide-recurring-life-pattern-stewardship-curriculum-2026-12-02`
- `general-guide-responsible-intervention-overreach-2026-12-03`
- `general-guide-responsible-leadership-under-pressure-2026-12-07`
- `general-guide-sincere-false-premise-correction-2026-11-30`
- `general-guide-smallest-faithful-action-embodied-awareness-2026-12-02`
- `general-guide-source-attribution-correction-2026-11-30`
- `general-guide-spiritual-language-harm-grief-responsibility-2026-12-02`
- `general-guide-stewardship-limited-authority-2026-12-02`
- `general-guide-stewardship-participation-not-domination-2026-12-05`
- `general-guide-stewardship-paternalism-safeguards-2026-12-03`
- `general-guide-stewardship-preserve-change-relinquish-2026-12-05`
- `general-guide-well-intentioned-interventions-unintended-consequences-2026-12-06`

## Non-approved records unique to each file

### Canonical only

- `general-guide-archive-fragmentation-coherence-near-miss-2026-12-07` — `RECOVERED_DIAGNOSTIC_FIXTURE_NOT_GOLD_STANDARD`
- `general-guide-narrative-sensemaking-near-miss-2026-12-07` — `RECOVERED_DIAGNOSTIC_FIXTURE_NOT_GOLD_STANDARD`

### Secondary only

- `general-guide-discernment-under-overload-2026-12-08` — `QUALITY_REVOKED_PENDING_REBUILD`

## Disposition

**Reconciliation required; no automatic merge.** The canonical ledger remains sole authority. Secondary-only approved records require source/evidence and governance review before canonical admission. Canonical-approved records missing from the secondary may be reconciled by stable ID only after confirming the secondary file's intended coverage/snapshot semantics. No records were modified, removed, renumbered, or promoted in this audit.

## Source snapshot fingerprints

- Canonical blob SHA: `ae83524a7146bc3e377815b2f9a1d4dbe6b0157e`
- Secondary blob SHA: `9b3aca069f563f04b7f9e52d6af0577e20fb1ee5`
