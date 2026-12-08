# Gold Star Verbatim Answer Match Policy

**Status:** Governing default; runtime implementation and regression coverage required  
**Effective:** 2026-12-08  
**Scope:** The Guide's approved Gold Star answer databank

## Default

Every user-approved canonical Gold Star is a frozen response asset. For an incoming visitor question, the runtime automatically serves the approved response **verbatim** when either:

1. The question matches the approved canonical query after safe normalization; or
2. A conservative thematic matcher finds a strong, unique topical match and the requested task/intent is compatible.

No separate per-record exact-answer activation or visitor instruction is required. Gold Star approval itself establishes the default answer-reuse policy.

## Match and fallback

- Exact normalized query always takes priority.
- Thematic match must have multiple substantive topic anchors, pass the configured score threshold, and win clearly over other candidates.
- Similar topic alone is insufficient when the requested task materially differs (for example, a practical how-to versus a causal explanation or comparison).
- Weak, ambiguous, multi-intent, or unrelated queries do not receive a canned Gold Star answer; they continue through normal answer composition/fallback.
- When matched, the canonical `expected_response` is the final visitor answer. Do not summarize, rewrite, shorten, expand, or let provider text replace it.
- Replay an approved doorway only if its canonical destination is independently verified and present in the record. Do not infer one.

## Implementation

- `general_guide_gold_standards.py`: loads approved canonical Gold Stars as answer assets and resolves exact or strong thematic matches.
- `general_guide_composition.py`: uses verbatim resolution before provider composition.
- `main.py`: final visitor boundary re-applies the same resolver after downstream processing, preventing answer drift.
- `tests/test_gold_star_verbatim_similarity.py`: regression tests for exact replay, thematic paraphrase, task mismatch, ambiguity, unrelated query, and provider bypass.
- Gold Star elevation acceptance must test the admitted candidate's exact visitor query and at least one held-out thematic paraphrase on primary and mirror. The generic smoke query alone is insufficient.

## Acceptance contract

For exact and accepted thematic matches:
- returned response equals canonical `expected_response` byte-for-byte after JSON decoding;
- response provenance identifies the Gold Star registry;
- provider generation is bypassed or any downstream rewrite is overwritten by the canonical response;
- primary and mirror return the same frozen answer and verified doorway.

For ambiguous or materially different questions:
- no canonical answer is forced;
- normal answer path remains available;
- negative controls verify no unrelated Gold Star leakage.

**Policy:** Gold Star approval means default verbatim answer reuse for exact and strong thematic matches, not merely permission to use an answer as an abstract structural exemplar.
