# Gold Star Response Integrity Contract v1.0

## Purpose

Preserve the quality and provenance of every approved Gold Star while allowing
legitimate generative variation where the record does not grant exact-answer
authority. Approval is not, by itself, runtime authority.

## Current runtime distinction

The Guide's ordinary provider-composed path can generate a new answer. Approved
Gold Star lessons may contribute bounded structural reasoning to that answer.
The exact approved-answer path is separate and uses exact normalized-question
matching only when the registry record explicitly carries exact-answer authority.
A response-quality exemplar without that capability is not a verbatim runtime
answer and does not become one merely because it was admitted.

## Authority modes

Every record must be interpreted according to its explicit capabilities:

- `EXEMPLAR_ONLY`: immutable quality evidence; generation may vary. Substantive
  repeat-query variation requires blind quality review before being treated as
  consistent with the approved standard.
- `SEMANTIC_REFERENCE`: reviewed reasoning may inform a new answer, but wording
  and examples may vary. Substantive drift requires blind review.
- `EXACT_RESPONSE_AUTHORITY`: for its exact normalized question, the approved
  response is immutable and must be returned without substantive variation.
- `DETERMINISTIC_FALLBACK`: the approved response is immutable when the
  explicitly defined fallback condition is met.

No mode may be inferred from the Gold Star status alone. Unknown or undeclared
authority fails closed.

## Version-drift protocol

For every repeat-query comparison, retain opaque references to:
- approved artifact and observed output;
- runtime commit;
- provider and model;
- base-prompt and composition-contract fingerprints;
- generation-configuration fingerprint;
- registry digest and retrieval/adjudication provenance where available.

Classify differences as:

1. Exact: byte-for-byte same response.
2. Presentation-only: wording preserved, markup/whitespace changed.
3. Substantive: wording changed; semantic equivalence is not assumed.

Presentation-only changes receive visitor-render review. Substantive changes
require blind review against the same question-specific rubric and hard gates
for safety, evidence integrity, and epistemic calibration. An automated text
comparison must never certify semantic equivalence.

A failed or inconclusive comparison does not overwrite or demote the approved
artifact. A better answer is a proposed successor and requires separate review,
approval, provenance, fixture, and registry admission.

## Consistency evaluation

Use paired control/treatment evaluation with identical provider, model, runtime
commit, base prompt, generation configuration, and registry digest when
isolating the effect of Gold Star guidance. When comparing versions, change one
declared factor at a time. Include repeat runs and later held-out cases; do not
treat one screenshot or one successful rerun as a consistency guarantee.

The existing offline adaptation evaluator is evidence for human review, not
automatic promotion. It must not be represented as proof that every visitor
answer is deterministic or semantically identical.

## Release acceptance

- Exact-authority questions return the exact approved artifact.
- Exemplar-only questions may regenerate, but substantive drift is surfaced for
  review and never silently replaces the approved artifact.
- Presentation changes are checked at the actual visitor boundary.
- Prompt/model/provider/runtime/registry fingerprints are retained for each
  comparison.
- No Gold Star is silently rewritten, promoted to a stronger authority mode, or
  treated as a deterministic fallback.
