# Gold Star Quality Admission Rubric v3.0

**Status:** Engineering admission gate; must pass CI and Gerald's final owner adjudication before merge or production use.  
**Applies to:** New quality adjudications and rebuilds; historical approvals remain immutable.  
**Authority separation:** Owner elevation approval, quality adjudication, registry admission, runtime authority, exact-answer authority, transfer authority, and display numbering are separate decisions. Passing this rubric grants none of the latter capabilities by implication.

## Admission thesis

Gold Star is a scarce quality designation for intellectual excellence, not for length, eloquence, confidence, familiarity, or the fact that an answer was once approved or appeared live. The answer must materially resolve its actual question with distinctive, well-grounded reasoning and a useful outcome. It must not merely sound sophisticated.

## Eight dimensions (score 0–5 each)

1. **Prose:** exact, clear, readable, economical, and tone-fit. No credit for verbosity or decorative language.
2. **Structure:** progression and hierarchy serve this question; no templated sections unless the task warrants them.
3. **Coherence:** claims, distinctions, mechanism, and conclusion connect logically; contradictions and unexplained leaps are absent.
4. **Question fit & competence:** answers the user's actual question; demonstrates domain-appropriate knowledge and reasoning; does not substitute generic advice or familiar Archive framing.
5. **Discernment & epistemic integrity:** separates fact, inference, interpretation, and uncertainty; confidence is calibrated; claims are supported or qualified; limits and abstention are handled honestly.
6. **Resolution & practical utility:** delivers the requested kind of resolution—explanation, distinction, decision, synthesis, method, or action—and makes it usable.
7. **Continuity & developmental value:** only where relevant, offers a genuinely helpful next step or canonical connection; no forced doorway, engagement bait, or irrelevant handoff.
8. **Adaptive learning integrity:** any transferred discipline is context-qualified, authorized, and bounded; no exemplar wording, facts, examples, citations, or doorway leakage; uncertainty triggers non-transfer or abstention.

## Hard threshold

A new adjudication passes only when all conditions hold:

- Eight numeric scores are present, finite, and within 0–5.
- **Every dimension ≥ 4.0.**
- **Mean score ≥ 4.6.**
- Question-fit/competence, discernment/epistemic integrity, and resolution/practical utility each ≥ 4.5.
- The owner's final adjudication is recorded as `adjudicated_by` and `adjudicated_at`; the explicit user elevation instruction is separately evidenced.
- Adjudication date, rubric version, exact question and exact answer identity, and criterion-level rationale are recorded.
- Each dimension has a specific rationale (minimum 40 characters) anchored to the actual response—not generic praise or score repetition.
- The rubric-grounded assessment states the answer's central thesis or resolution, its distinctive reasoning/mechanism, the strongest limitation or uncertainty, and why it is materially better than competent generic treatment; Gerald's explicit elevation instruction is the final approval.
- Applicable factual/evidence claims are source-grounded or explicitly marked as inference/uncertainty. Unsupported material claims are a fail, not a score deduction that can be averaged away.
- The answer is assessed against the visitor's question and intended use; no fixed length, universal essay structure, or automatic Archive connection is required.

## Automatic rejection / non-compensable defects

Reject or return for rebuild if any applies:

- Generic, interchangeable advice could answer many unrelated questions with little change.
- No central thesis, meaningful distinction, causal/mechanistic explanation, or question-specific resolution where the question demands one.
- Sophisticated phrasing masks shallow reasoning, circularity, unsupported claims, or missing practical consequence.
- The answer is long but repetitive, padded, or poorly prioritized.
- Claims exceed the evidence, uncertainty is concealed, or citations/provenance are fabricated.
- A canonical Archive doorway is appended rather than integrated and relevant—or a doorway is invented when none is authorized.
- A response is admitted based on owner approval, assistant self-rating, live delivery, registry presence, or prior Gold Star status alone.
- A quality PASS is treated as runtime, exact-answer, fallback, transfer, or serial authority.

## Required review record

Store an immutable adjudication with:
- status, rubric_version, adjudicated_by, adjudicated_at (Gerald Daquila); assessment_prepared_by
- exact-response SHA-256 and exact-question SHA-256
- eight dimension_scores
- eight response-specific dimension_rationales
- criterion_level_rationale explaining thesis/resolution, mechanism/distinctiveness, limitation, and comparative quality
- evidence_basis (sources or explicit evidence/uncertainty statement)
- question_fit_summary
- separate owner-approval provenance
- authority boundaries: quality status does not grant any runtime capability

## Gate semantics

Missing, malformed, conflicting, or stale adjudication evidence fails closed. Canonical current revocation supersedes stale legacy projections. A historical v2 adjudication remains interpretable under its original rubric and is not retroactively rewritten; v3 applies to new adjudications and rebuilds. Quality admission remains a predicate, never a capability grant.

## Test contract

Tests must cover score floor, mean floor, and critical-dimension floors independently; malformed/missing/NaN/infinite/out-of-range scores; missing or generic dimension rationales; missing response/question hashes and evidence basis; unsupported claims and generic-answer near misses as human-review rejection cases; approved-but-revoked, stale legacy, pending, candidate, and malformed ledger states; complete v3 PASS and legacy v2 compatibility; quality admission never enabling exact answer, fallback, runtime transfer, active contribution, or serial allocation; and rebuilt responses requiring fresh adjudication, not inherited prior approval.

A passing machine validator proves record completeness and threshold compliance only. It does not replace Gerald's final substantive adjudication or prove live visitor quality.
