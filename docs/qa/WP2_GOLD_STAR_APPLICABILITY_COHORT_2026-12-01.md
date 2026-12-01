# WP2 subject and applicability cohort — 2026-12-01

**Status:** Expanded read-only diagnostic complete. No runtime retrieval, registry, provider, or production configuration changed.

## Evidence identity

- Pull request: [#2403 — expand held-out subject and applicability diagnostics](https://github.com/GeraldDaquila/living-archive-backend/pull/2403)
- Workflow: [WP2 retrieval/applicability baseline #46549330813](https://github.com/GeraldDaquila/living-archive-backend/actions/runs/46549330813)
- Artifact: `wp2-gold-star-retrieval-baseline.zip`, artifact ID `15440481605`
- Measured application merge ref: `6d0a5aa799ce0dbfde50e4e7ba00297858b5f4fc`
- PR head: `96c20ee1b95ae69b4ecaa53e2480979d2bf9ffde`
- PR base: `898b358c617ac1ee2aa6c9dfb11e245caeba4246`
- Canonical registry: unchanged from the WP2 baseline; the report binds the same registry hash.

The artifact contains:
- `gold-star-retrieval-baseline.json`
- `gold-star-applicability-cohort.json`
- `selector-microbenchmark.txt`

## Cohort structure

The expanded diagnostic separates four things that must not be conflated:

1. **Inquiry family:** what kind of question the visitor is asking.
2. **Subject domain and scope:** what the question is about and at what scale.
3. **Task intent:** whether the visitor wants explanation, reflection, operational help, a decision, or policy guidance.
4. **Gold Star transfer role:** whether a candidate is core, conditional, related-conditional, exact-only, response-quality-only, or ineligible.

Domain/scope/task labels in this report are technical-steward annotations, explicitly marked as pending held-out review. They are not independent ground truth and are not yet runtime policy.

## Main findings

### 1. Personal lived-experience transfer is too restrictive

The paraphrase:

> How can someone live with pain without letting it define their whole identity?

is classified as `personal_lived_reflective` with high confidence, but retrieves no Gold Star candidate. The relevant approved structural lesson has reasoning family `pain_identity_distinction_and_self_continuity`.

The existing compatibility contract permits `humane_orientation` for this family but does not admit the specifically relevant pain/identity distinction. The adjacent family probe without identity focus is correctly distinct; the new allowance must therefore require both an identity-focus signal and pain/suffering subject cues.

### 2. Adjacent organizational questions are being conflated

The negative query:

> Why do teams sometimes resist organizational change?

retrieves `gs-2026-11-21-organizational-acknowledgment-without-learning` at score 0.602.

That lesson is intended for questions about organizations repeating failures despite public acknowledgment, reviews, or commitments to change. Resistance to organizational change is adjacent, not the same inquiry. The query is currently classified as `unknown`, so the compatibility layer does not enforce the distinction.

This is a hard negative-boundary violation in the expanded cohort.

### 3. The community policy gate works, but generic lexical retrieval leaks the same candidates

The governed community-tradeoff policy route correctly avoids activation in all four negative controls. However, generic lexical retrieval still returns policy-specific candidates in two of those controls:

| Negative query | Leakage |
|---|---|
| “How should a community organize a shared garden?” | Returns both the community-freedom and community-rule-design lessons among four candidates |
| “What is individual freedom?” | Returns the community-freedom decision lesson |

Both are returned outside the governed policy match basis. Therefore the policy-specific gate is not enough: generic lexical selection also needs subject/task compatibility.

Positive policy probes remain intact:
- 4/4 expected candidate targets are present across the four positive cases.
- The conditional rule-design probe returns the expected conditional candidate with the expected role and governed-policy match basis.
- The exact community-freedom and exact rule-design probes preserve exact-match behavior.
- The conditional rule-design query contributes 4,744 characters of provider instruction; the explicit stakeholder-obligations query contributes 4,490 characters. These are prompt-budget observations, not evidence that every candidate is necessary.

### 4. Decision-rights candidate policy is internally consistent

The eight-case decision-rights benchmark reports:
- Candidate-set precision: 1.00
- Candidate-set recall: 1.00
- Conditional precision/recall: 1.00
- Related-conditional precision/recall: 1.00
- Abstention agreement: 8/8

**Important limitation:** the benchmark labels are marked `TECHNICAL_STEWARD_SELECTED_BENCHMARK` and `ground_truth_eligible=false`. These are diagnostic consistency results against the current steward-selected labels, not independent quality or visitor-outcome claims.

### 5. Provider-exhaustion policy remains correctly bounded

The provider-exhaustion query selects `general-guide-public-commons-civic-renewal-2026-11-24` as the core candidate, and the active contribution contains the same ID. The same policy returns no candidate when the provider-outage condition is absent.

### 6. Inquiry-family classification has useful foundations but missing visitor intents

All nine existing family probes pass their current assertions, including:
- Personal lived reflection and identity focus
- Epistemic distress versus ordinary metaphysical curiosity
- Institutional governance
- Technical cache integrity

However, important visitor intents still fall through to `unknown`, including personal relocation decisions and adjacent organizational-change questions. The family contract also has no explicit families yet for operational place stewardship or abstract philosophical definitions.

A passing probe set does not mean the family taxonomy is complete; the uncovered categories are the next design task.

## WP2 structural correction proposed

The next runtime PR should make the smallest subject/applicability correction, not widen semantic retrieval or lower global thresholds.

1. **Pain and identity:** admit `pain_identity_distinction_and_self_continuity` for `personal_lived_reflective` only when identity focus and pain/suffering subject cues are both present. Do not admit it for a generic “how should a person live with pain?” question without identity focus.
2. **Institutional learning vs. change resistance:** distinguish `institutional_learning` from `organizational_change_resistance`. Allow `organizational_acknowledgment_without_institutional_learning` for the former and reject it for the latter.
3. **Personal decisions:** classify first-person life-transition decisions separately. Retain only applicable decision lessons such as `ethical_tradeoff` or `transition_under_uncertainty`; exclude Gold Star meta-adjudication and scope-governance lessons.
4. **Place stewardship:** classify garden/land/place operations separately and prevent community-rule/freedom lessons from entering through generic lexical overlap. Preserve any genuinely relevant stewardship/project lessons.
5. **Philosophical definitions:** distinguish “What is individual freedom?” from a community policy decision and prevent the community-freedom decision lesson from being transferred as a definition.
6. **Preserve existing governed routes:** decision-rights, community-tradeoff, exact-match, and provider-exhaustion contracts must remain intact.

## Acceptance gates for the runtime correction

- Pain/identity paraphrase retrieves the intended structural lesson.
- Pain without identity focus does not retrieve that lesson.
- Organizational-learning positive retrieves the intended lesson; organizational-change-resistance negative excludes it.
- Personal relocation retains at most the relevant general ethical-tradeoff candidate and excludes Gold Star meta lessons.
- Shared-garden and abstract-freedom queries exclude the community-rule/freedom candidates while preserving genuinely applicable alternatives.
- Decision-rights precision/recall and abstention tests remain unchanged.
- Community exact/conditional policy tests remain unchanged; negative policy and lexical leakage controls pass.
- Provider-exhaustion behavior remains unchanged.
- Semantic warmup remains disabled; no new synchronous model call is introduced.
- Full focused and release suites pass before merge; primary and mirror are verified only after the merge.

This is a retrieval/applicability correction. It must not copy exemplar answer text, facts, examples, citations, or doorways into visitor responses. The intended transfer is reasoning discipline, not answer reuse.
