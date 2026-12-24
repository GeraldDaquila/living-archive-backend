# Gold Star quality invariant — mandatory engineering contract

**Invariant ID:** `GOLD_STAR_FLOOR_LLM_CEILING`

> **Gold Star establishes the floor. LLMs may raise the ceiling. LLMs must never become the floor.**

## Required runtime behaviour

1. Before optional LLM enrichment, construct a substantive, question-specific answer from provider-independent Gold Star material and approved deterministic reasoning.
2. Retain that baseline as an immutable request-scoped artifact through every provider attempt, repair, retry, and final-delivery transformation.
3. An LLM candidate may be delivered only when it passes the shared response-integrity gate **and** preserves the baseline's required content, constraints, evidence boundaries, and requested task.
4. If the candidate fails, deliver the validated Gold Star baseline. Provider timeout, exhaustion, rejection, malformed output, or rendering failure must not erase it.
5. If no substantive baseline can be constructed, report an explicit unavailable state. Do not label the response as Gold Star-compliant, successful recovery, or a completed answer.
6. Candidate retrieval, prompt exposure, provider-reported selection, and provider success are not proof of application, retention, or improvement.

## Prohibited substitutions

- The response-integrity gate is not the baseline generator.
- A provider-generated answer is not the baseline.
- A generic outage notice is not the baseline.
- An empty or generic deterministic fallback is not the baseline.
- HTTP 200 is not evidence that the quality floor was met.

## Change control

This invariant is constitutional to USE's answer architecture. No refactor, provider-routing change, recovery change, cache change, or deployment may weaken or bypass it. Any proposed change must include tests proving baseline construction without LLM availability, safe enrichment, fallback to baseline on enrichment failure, and identical enforcement on primary and mirror.

## Acceptance gate

A change is not accepted as implementing this invariant until the runtime orchestration actually constructs, retains, validates, and delivers the independent baseline. Documentation or telemetry alone does not satisfy acceptance.

## Runtime implementation status

The current implementation adds `gold_star_baseline.py`, which constructs a provider-independent answer through the deterministic recovery bank and admits it only when the shared response-integrity floor passes. `general_guide_composition.py` constructs this baseline before provider routing, retains it during composition, restores it when the LLM candidate fails the same integrity floor, and delivers it when provider routing returns no candidate. `main.py` now rechecks provider-authored output after terminal recovery and doorway transformations at the final visitor JSON serialization boundary, restoring the admitted baseline when the provider answer no longer retains it.

This is a bounded implementation, not yet universal coverage. Source-specific, personal-reference, and any other query for which no deterministic answer passes the shared floor may still have no admitted baseline. A passing integrity check also does not prove that an LLM candidate is stronger than the baseline. The current enrichment gate conservatively requires the complete baseline text to remain in the candidate (normalized for whitespace and case); candidates that rewrite or omit any baseline text are rejected. This proves textual retention only, not semantic equivalence or improvement.

**Important unresolved limitation:** textual retention does not establish that appended material is consistent with the baseline. A candidate could preserve every baseline sentence and then add a qualification, exception, or conclusion that materially contradicts or weakens it. The shared response-integrity floor and the current bounded question-family checks are not universal contradiction detectors; a passing result must not be represented as proof of enrichment consistency. Until a defensible, task-bounded consistency validator exists, this implementation must not claim that arbitrary LLM-added material is safe enrichment. Comparative non-regression / improvement evidence remains required. Do not certify the invariant as universally satisfied until uncovered cases are addressed and tested on both primary and mirror.
