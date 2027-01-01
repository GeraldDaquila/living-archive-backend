# Stage 2 near-miss batch capture — January 1, 2027

**Classification:** NEAR_MISS / Stage 2 not admitted  
**Source:** Seven user-supplied screenshots in the January 1, 2027 calibration session. Original images remain in the conversation attachment set; do not replace them with reconstructed text.

## Capture manifest

| Capture | Visible subject | Disposition |
|---|---|---|
| 1 | Constitutional foundations / T4 Codices and public Living Archive translation layer | Near-miss; duplicate-family member |
| 2 | Same constitutional foundations response | Near-miss; duplicate capture of capture 1 |
| 3 | Governance architecture and institutional relationships | Near-miss |
| 4 | Legitimate stewardship versus coercive institutional control | Near-miss |
| 5 | Regenerative land practices translated into community practice | Near-miss |
| 6 | Researcher assessment of source reliability and evidence | Near-miss |
| 7 | Small international community applying Living Archive institutional foundations | Near-miss |

There are seven image captures and six visibly distinct question/answer units because captures 1 and 2 are substantially duplicate views. Exact question/answer transcription and image SHA-256 values must be extracted from original image bytes before registry admission. No reconstructed wording in prior assistant commentary is authoritative.

## Provisional content review (not Stage 2 adjudication)

The prior conversational assessment averaged approximately 4.28/5 across six distinct visible units. That is only a preliminary editorial rating, not the repository's mandatory eight-dimension v3 adjudication and not owner approval. Gold Star count admitted from this batch: zero.

## Structural deficiencies identified in the visible responses

1. **Method substituted for execution:** several responses explain what should be retrieved or evaluated but do not actually retrieve, quote, compare, or identify the requested governing material.
2. **Claim-level evidence is absent:** no complete passage-level citation map binds substantive claims to the source text.
3. **Institutional relationships remain abstract:** no actual institution/function/authority/relationship map is produced for the governance-architecture query.
4. **Normative safeguards are not source-classified:** the stewardship/control response gives sound analytical tests but does not distinguish Archive-mandated safeguards from general governance reasoning.
5. **Applied Stewardship translation is insufficiently operational:** the response names practice areas but does not adequately map actual community priorities, resource conflicts, responsibility assignment, and decision sequence.
6. **Research reliability is described rather than demonstrated:** there is no actual source inventory, provenance comparison, contradiction example, or verification result.
7. **Community institutional formation lacks a traceable architecture:** proposed institutions/arrangements are discussed without a source-backed map of which elements are expressly established and which are proposals.
8. **Doorway/continuation evidence:** the continuation cards and canonical destinations must be captured and verified against live published resources; a plausible title or theme is not sufficient.
9. **Runtime delivery is not proven by screenshot quality:** the exact visitor request-to-response path must be exercised against the corrected current production commit.

## Stage 2 vs Stage 1 boundary

This issue preserves the batch as near-miss evidence and authorizes the engineering investigation under the existing owner-controlled workflow. It does not itself approve any candidate response as a Gold Star. Follow `docs/qa/OWNER_CONTROLLED_TWO_STAGE_GOLD_STAR_PROCESS.md`: Stage 1 is repair, tests, merge, deploy, identity verification, then owner retest; Stage 2 begins only after explicit owner approval of the exact visitor-facing result and proceeds through automated admission evidence and canonical registry elevation.

## Existing system findings

- Main at inspection: `0143dca9013efd594725bae2a451c4ebcf38d0b6`.
- Latest orchestrator push run `53092310451`: candidate-scoped primary/mirror acceptance passed, but admission preflight was skipped by its event condition.
- The produced artifact explicitly excludes inventory-wide relevance/transfer evaluation.
- Existing Stage 1 Calibration Set 2 fixtures are not equivalent to this January 1 batch; do not silently conflate them.
- Preserve the prior #3025 safeguard: never invent/reconstruct screenshot-exact questions or answers and represent them as verbatim source captures.

## Acceptance requirements

- Recover original screenshot bytes; record file names, SHA-256 digests, exact query text, exact visible answer text, continuation card text, and duplicate group.
- Map each exact response to the v3 eight dimensions with a specific rationale; enforce non-compensable thresholds and evidence requirements.
- For every Archive claim, retrieve exact authoritative resources and record exact passage/title/version/URL; classify every claim as directly supported, inference, general knowledge, unresolved, or unverified.
- For governance architecture, provide an institution/function/authority/relationship map and mark every unsupported link as unknown rather than filling it.
- For stewardship/control, separate established source provisions from analytical safeguards and proposed institutional design.
- For Applied Stewardship, cite actual field-guide material and construct a site-specific phased action sequence with participation, resource/capacity, responsibility, indicators, and review.
- For source reliability, demonstrate provenance, source authority, conflict handling, and retrieval-limit distinctions against real records.
- For community formation, deliver a source-backed architecture and clearly label adaptations and proposals.
- Validate live canonical doorways and exact continuation-card parity.
- Add matched-pair tests for failure recovery, preserving complete good answers, unrelated-question non-capture, source-missing/failed-retrieval honesty, and safety/handoff bypass.
- Exercise actual visitor route, final boundary, serialization, and primary/mirror separately.
- Correct workflow truthfulness so green push production acceptance cannot be mistaken for Stage 2 admission preflight.
- Update checkpoint with current main SHA, candidate commit, test links, deployment fingerprints and explicit per-gate PASS/HOLD/UNVERIFIED status.

**Never infer Stage 2 approval, source evidence, screenshot transcription, live parity, or a Gold Star designation from a green unit test or successful push workflow.**

## Orchestrator truthfulness defect — verified source
Current `.github/workflows/gold-star-elevation-orchestrator.yml` has:
- `preflight.if: github.event_name == 'pull_request' || github.event_name == 'workflow_dispatch'`
- `production-e2e.if: github.event_name == 'push' || (...workflow_dispatch...)`

Therefore a push to main runs live candidate acceptance but intentionally skips admission preflight. The job title/artifact can be misread as a comprehensive elevation decision unless the report clearly says admission preflight NOT RUN / UNVERIFIED. Branch protection/ruleset enforcement could not be independently queried through this integration; do not claim the workflow is a required merge check without verification.

## Candidate changes required before Stage 1 merge
- Keep PR preflight as PR-scoped quality/authority/integrity verification.
- On main push, retain candidate-scoped production acceptance without pretending it performed Stage 2 admission.
- Change the push artifact summary to explicit `stage_2_admission_preflight: NOT_RUN (by design)`, with `stage_2_admission_status: UNVERIFIED`.
- Add a manual or candidate-scoped Stage 2 validation entry point for a specific owner-approved response packet; it must bind to exact question, exact answer SHA-256, evidence basis, owner approval artifact, and canonical registry identity.
- Keep Stage 1 merge/deploy independent of Stage 2, in accordance with the fixed owner-controlled process.
- Do not make Stage 2 automatically run or auto-admit merely because main changed.

This is a reporting/control-plane repair. It must not be solved by simply running every inventory test on every push or by adding a second human reviewer.
