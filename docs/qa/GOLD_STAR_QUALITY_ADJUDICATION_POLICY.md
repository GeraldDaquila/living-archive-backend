# Gold Star Quality Adjudication — Approval Is Not Quality

**Status:** Required corrective policy, proposed in branch `fix/gold-star-quality-adjudication-discernment-20261209`  
**Trigger:** Discernment-under-overload record failed independent quality reassessment on 2026-12-09.

## Governing distinction

A visitor's explicit elevation instruction is authentic owner approval and must be preserved as provenance. Approval is not proof of quality by itself; the answer must still satisfy the published rubric and its evidence thresholds. Gerald is the sole final adjudicator. The rubric-grounded assessment, owner decision, engineering admission, and runtime authority remain distinct evidence axes, not separate approval authorities.

Never erase or rewrite the fact that an owner approved a response. If later review establishes that the answer falls below the standard, preserve its historical approval and evidence, but revoke its present quality standing and all Gold Star-derived eligibility until it is rebuilt and reviewed.

## Quality review standard

Evaluate the actual visitor answer—not its registry label, length, format, apparent helpfulness, or prior rating—against the eight question-dependent dimensions in `GOLD_STAR_ADAPTIVE_INTELLIGENCE_STANDARD_V2.md`:

- prose, structure, coherence;
- question-fit and intellectual competence;
- discernment and epistemic integrity;
- resolution and practical utility;
- continuity/developmental value when relevant;
- adaptive learning integrity.

For conceptual or consequential questions, additionally inspect whether the response develops a defensible model, makes the important distinctions, explains mechanisms and trade-offs, handles uncertainty and counterexamples, and synthesizes the reasoning into meaningful resolution. This is not a mandatory template for every question; the review criteria must fit the task.

## State model

Track at least these independent states:

1. **Owner disposition:** reviewed / explicitly approved / withdrawn / not yet reviewed.
2. **Quality adjudication:** not assessed / pass / fail / needs rebuild.
3. **Engineering admission:** preflight / validated / merged / deployed / live verified.
4. **Runtime authority:** exact-answer / active contributor / deterministic fallback / transfer / standalone / none, each independently authorized.

A response must not be described as Gold Star quality unless the current rubric assessment passes and Gerald explicitly approves elevation. Automated checks validate the assessment's completeness, thresholds, hashes, provenance, and authority boundaries; they do not create a second decision-maker. Engineering checks cannot certify intellectual quality. A doorway or screenshot proves presentation/provenance, not response excellence.

## Fail-closed behavior

- A failed quality adjudication disables Gold Star quality standing, answer/learning/fallback/transfer eligibility, and any rating presented as current.
- Preserve frozen original answer, approval evidence, screenshot provenance, and doorway as historical evidence.
- Do not quietly edit a frozen response. Rebuild as a separately versioned candidate; then prepare a fresh rubric-grounded quality assessment, obtain Gerald's explicit final adjudication, and run task-fit/evidence, canonical doorway, and negative/contamination controls.
- Keep original benchmark identity and historical status visible. Use an explicit quality disposition rather than silently changing approval history.
- Quality assessments must identify the assessment preparer, owner adjudicator, adjudication date, rubric version, evidence basis, and whether a numeric rating is an assistant assessment or user score. A numeric score without criterion-level rationale is not a valid Gold Star verdict.

## Discernment-under-overload re-adjudication

Candidate: `general-guide-discernment-under-overload-2026-12-08`

Disposition: **FAIL_GOLD_STAR_QUALITY_REVIEW — QUALITY_REVOKED_PENDING_REBUILD**

The prior 9.4/10 assistant rating is withdrawn. The live answer is useful basic productivity guidance, but it does not explain discernment deeply enough for Gold Star quality: no developed account of signal versus salience, evidence versus urgency, overload's effects on judgment, competing interpretations, consequence, uncertainty, or accountable choice. Its eight tips are not integrated into a substantive conceptual method; its neuroscience sentence is too simplified; and its Archive pathway is merely topical rather than intellectually connected.

Required replacement work is recorded in the canonical registry's `quality_adjudication.required_rebuild`. The original response remains preserved as visitor evidence, not as a current Gold Star answer.

## Architectural correction required

The registry validator and elevation orchestrator should eventually enforce this state separation for all new admissions and re-adjudications. Until that enforcement is implemented and tested, registry status must not be treated as an automatic quality verdict. A static record-specific regression is necessary but not sufficient to certify the site-wide architecture.
