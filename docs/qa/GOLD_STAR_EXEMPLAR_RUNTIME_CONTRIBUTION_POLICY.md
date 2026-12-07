# Gold Star response-quality exemplar runtime contribution

**Status:** Governance boundary and registry reconciliation; runtime authority changes require explicit record-level approval.
**Effective policy date:** 2026-12-07

## Rule
Gold Star response-quality approval preserves a frozen response as an immutable quality reference. It does not, by itself, authorize active quality contribution, adaptive/runtime transfer, exact-answer delivery, deterministic fallback, or doorway reuse.

A response-quality exemplar becomes an active runtime-learning contributor only when its canonical record in `docs/qa/gold_standard_registry.json` explicitly sets `runtime_transfer: true` and `gold_star_capabilities.active_quality_contributor: true`, and a matching complete qualitative review exists. This is an individual, record-level authorization, not a generation-class default.

## Transfer boundary
For an individually activated exemplar, runtime contribution is limited to its reviewed, subject-specific structural guidance. Retrieval must honor the approved query, known theme, related question variants, qualifying context, and abstention boundary.

Never transfer exact answer text, unsupported facts, examples, citations, or doorways across questions. Exact-answer authority remains separately governed and exact-match only. Deterministic fallback remains false unless an individual canonical record explicitly authorizes it. Exemplar approval does not make its factual content universal Archive doctrine.

## Authority and scope
The canonical registry currently contains **284 records, 241 approved records, 140 active runtime contributors, and 100 approved response-quality exemplars (98 standalone)**. These are distinct measures. The historical figure of 63 exemplars is a prior inventory snapshot and is not the current activation denominator.

Only individually authorized records are active contributors. Standalone response-quality records, exact-only records, superseded historical records, pending candidates, near-misses, and diagnostics retain their record-specific boundaries. A broad class label or qualitative-review entry cannot override a canonical record's explicit non-runtime boundary.

## Governance
The canonical registry and qualitative-transfer review are one governed dataset. Every active runtime contributor has exactly one complete qualitative review, and every review entry must resolve to an approved, runtime-active canonical record. Display serials are not runtime eligibility criteria.

## Validation
- Runtime-active IDs in the canonical registry equal qualitative-review IDs exactly.
- Each active contributor has exactly one complete subject-specific structural review.
- Exact-query answer authority remains separate and exact-match only.
- Structural retrieval abstains outside qualifying contexts.
- Deterministic fallback, cross-question answer-text transfer, and doorway transfer remain disabled by default.
- Record-specific non-runtime and superseded boundaries remain intact.
- Registry integrity, lesson retrieval, negative controls, and Guide regressions pass before merge/deployment.
