# Selected-attempt gate whole-history integrity audit — 2026-12-05

## Scope

Source review of `transport_attempt_selection.py`, `transport_output_acceptance.py`, `transport_selected_output_gate.py`, and their candidate tests at head `2a596294989252e566a2428718fa175dd8a4fefa`. Candidate-only audit; no provider/runtime wiring or execution.

## Finding

The selection/output gates filter the caller-supplied event sequence to the selected invocation and validate that selected subset's expected successful phases. They do not validate that the complete supplied history is itself a well-formed, closed attempt ledger.

In particular, `validate_selected_attempt` builds an ID-to-events map but validates only `attempts[selection.invocation_id]`. `validate_output_acceptance` likewise extracts only events matching the acceptance invocation. The combined selected-output gate invokes both validators but has no independent whole-history validation step.

Therefore, a valid selected attempt can coexist in the input with unrelated malformed/orphan phase events, duplicate entry records or a nonselected attempt with inconsistent phase order/provider-model metadata, while the selected subset still passes. This is distinct from the prior incomplete-nonwinner finding: even a nonselected attempt that is terminal but malformed can be ignored by the winner gate.

## Test coverage boundary

Existing tests establish winner identity, selected lifecycle completeness, provider/model match, timeout rejection for a selected attempt, and a valid failed-retry + winner example. They do not assert that every event in the supplied history belongs to a collector-validated lifecycle or that every nonwinner has a valid terminal disposition.

## Recommendation

If the contract is intended to certify full retry lineage, validate the entire immutable collector snapshot before winner/output checks: unique entry per invocation, legal per-invocation phase sequence, consistent provider/model, exactly one terminal disposition, no event after terminal, and explicit retry disposition for every nonwinner. Then separately bind selected winner and exact output receipt. Add adversarial tests for malformed-but-terminal nonwinner, orphan phase, duplicate entry, cross-provider event, and post-terminal event alongside an otherwise valid winner.

If the contract intentionally validates only the chosen attempt, narrow its description and keep whole-history/capture lineage as a separate acceptance requirement.

## Evidence boundary

This is a candidate contract-scope gap, not evidence of a live Provider Bank runtime defect. The modules are isolated test seams and consume caller-provided event lists and records. No real provider traffic, capture, production wiring, or deployment occurred.
