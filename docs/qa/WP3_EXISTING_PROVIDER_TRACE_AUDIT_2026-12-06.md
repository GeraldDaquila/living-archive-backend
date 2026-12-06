# WP3 Run 39 — Existing Provider Trace Audit and Instrumentation Boundary

**Date:** 2026-12-06  
**Status:** Audit plus proposal-branch instrumentation scaffold and passing focused CI; not merged or deployed  
**Branch:** `docs/ale-core-certification-separation`  
**Related evidence:** [Run 39 divergence diagnostic](WP3_RUN39_PROVIDER_DIVERGENCE_DIAGNOSTIC_2026-12-06.md)

## Audit result

The repository already contains partial, request-correlated provider telemetry. The next step is not to create a second trace system.

### Existing mechanisms verified on main

- `gold_star_adjudication_trace.py` defines request-local ContextVar ledger state and request correlation.
- `begin_provider_route()` opens a route for `general_guide_composition`; `set_provider_route_candidate_count()` records eligible candidate count.
- `record_provider_candidate_attempt()` and `record_provider_candidate_outcome()` count calls, successes, failures, and admission denials.
- `finish_provider_route()` records fixed terminal dispositions such as `provider_succeeded`, `provider_exhausted`, `no_eligible_candidate`, `budget_skipped`, and `admission_blocked`.
- `current_request_context()` returns content-free aggregate counters. `current_provider_route_context()` exposes current route context.
- `provider_bank.py` emits operational logs with provider/model, outcome, elapsed time, selected health/latency context, and bounded contract-rejection reason codes in some paths.
- Provider selection is dynamic: capability/eligibility, health/cooldown and half-open state, recent success/failure, latency prediction, quality history, configured priority, and quota/admission all influence arbitration.
- The capture harness records final response provenance and route metadata, but does not attach the complete candidate-level arbitration history to each captured request report.

## Implemented on proposal branch (not main / not live)

The proposal branch now has a bounded request-local ordered candidate event list, and `provider_bank.py` records eligibility snapshot, health skips, quota denial, attempt start, timeout/upstream error, contract rejection, and success. It emits candidate events in the terminal route log. Focused contract tests pass (47 tests, GitHub Actions run 12). The recorder caps at 16 events and signals truncation. The elapsed-time field is currently clamped raw milliseconds rather than a true coarse bucket and should be corrected before treating it as privacy-minimized telemetry. Candidate labels use a constrained-character filter and redaction markers, not a strict provider/model allowlist; review tightening is still warranted.\n\n## Remaining artifact integration gap\n\nThe WP3 capture JSON records visitor `request_id`, response provenance, route source, processing, and runtime identity, but it does not attach the provider candidate event list. The route terminal event is available in Render application logs under the same request ID when the route executes and the log is retained. This supports manual correlation, not self-contained artifact analysis. Aggregated counts cannot distinguish, for example:

- candidate filtered as ineligible vs. candidate blocked by health/cooldown;
- candidate selected but denied local quota admission vs. outbound call attempted;
- timeout/upstream error vs. empty output vs. parse/contract rejection;
- one failed candidate followed by successful fallback vs. full exhaustion;
- a final deterministic response caused by no eligible lane, budget expiry, admission denial, provider failures, or output-contract rejection.

Console logs can contain pieces of this evidence, but the capture artifact does not reliably bind those events into one request-local record. Therefore a report-only diagnosis from final provenance remains underdetermined.

## Minimal extension to the existing ledger

The bounded list and provider-bank event hooks are already present on the proposal branch. Next implement a privacy-safe artifact/log correlation path or explicitly export a trace envelope from the visitor boundary; do not add a parallel trace service.

For each candidate disposition, capture only:
- route/attempt ordinal and candidate ordinal;
- approved provider/model identifier (or fixed redacted lane ID);
- decision stage: eligibility, health/cooldown, quota admission, outbound attempt, or contract validation;
- fixed reason/outcome enum (e.g. `eligible`, `capability_mismatch`, `health_open`, `cooldown`, `quota_denied`, `attempt_timeout`, `upstream_error`, `empty_output`, `parse_rejected`, `contract_rejected`, `success`);
- health tier and half-open boolean as observed at selection;
- fallback ordinal and elapsed-time bucket;
- terminal disposition and request correlation token.

Use the existing maximum candidate/event count (16), fixed enum allowlists, and truncation indicator; consider reducing to 8 if typical route coverage fits. Preserve ContextVar request isolation and reset semantics. Do not log or serialize prompts, visitor answers, raw provider error bodies, secrets, user/session identity, or free-form exception text. Existing bounded log messages may remain, but the artifact should rely on structured fields.

## Required tests before live use

1. Candidate skipped for health/cooldown is represented distinctly from outbound failure.
2. Admission denial increments the correct counter and does not count as an outbound attempt.
3. Timeout, upstream failure, empty output, parse rejection, contract rejection, and success map to fixed outcome codes.
4. Fallback ordinal/order and terminal reason remain coherent after multiple candidate attempts.
5. No-candidate and request-budget-exhaustion paths emit a terminal record.
6. Trace is bounded and marks truncation rather than silently growing.
7. Concurrent requests cannot leak candidate events across ContextVar boundaries.
8. Serialization rejects forbidden keys and free-form payload values; prompt/answer/secrets never appear.
9. Existing request ledger schema consumers and provider routing behavior remain unchanged when trace collection is enabled.
10. Unit tests use mocked provider calls; no live provider calls, quota changes, health resets, or forced LLM selection.

## Decision

This audit confirms a **structured trace extension is the smallest missing observability layer**. It does not identify Run 39's actual cause, and it does not justify changing provider priority, credentials, quotas, or health state. Implement on this proposal branch, run focused tests and CI, then request a separate authorization before any live capture or production merge.


## Visitor-boundary and WP3 correlation integration — 2026-12-06 follow-up

Proposal-branch commits added a fixed-schema, request-local provider candidate trace envelope at the final Guide visitor JSON seam. It contains an opaque 32-hex request correlation token, event count, truncation flag, and bounded event list; it excludes prompts, answer text, and provider error bodies. The WP3 capture harness accepts only X-Request-ID/X-Correlation-ID headers (length-bounded) and records its opaque capture token, visitor response request ID, and any trace envelope in the probe report. These fields are diagnostic telemetry, not a provider quality or semantic certification verdict.

Relevant commits: visitor seam `62e0b82`; capture correlation/report `15a2046`, `08f3610`, `1895483`; trace tests `d3dc25b`, `fedaf7a`; capture header forwarding fix `a275cbf`; expanded workflow triggers `e45faab`.

Verification status at this update: prior trace-contract CI Run 14 passed 47 tests. Expanded CI Run 17 (`47606539072`) was queued when checked and has not completed. The capture harness header-forwarding defect was corrected in `a275cbf`, but that correction did not produce a new workflow run in the available GitHub action lookup. Therefore the visitor-boundary/artifact integration remains **unverified**, and no live capture has yet established whether candidate events appear in the WP3 artifact. Do not infer Run 39 root cause from this instrumentation alone.
