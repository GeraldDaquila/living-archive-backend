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