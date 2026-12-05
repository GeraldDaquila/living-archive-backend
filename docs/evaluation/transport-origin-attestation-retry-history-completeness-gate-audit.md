# Retry-history completeness gap in selected-attempt acceptance — 2026-12-05

## Scope

Candidate-only review of `transport_attempt_selection.py`, `transport_selected_output_gate.py`, and lifecycle collector contracts.

## Finding

`validate_selected_attempt(events, selection)` groups records by invocation ID, then validates only the selected invocation's history. It does not inspect other invocation IDs in the supplied history for missing entry/terminal events, incomplete lifecycle, duplicate IDs across orchestration decisions, or whether the selected winner was chosen after a fully accounted retry sequence.

The `TransportAttemptCollector` and `TransportPhaseCollector` expose `incomplete_invocations()`, but selected-output acceptance does not consume or enforce that completeness signal. Therefore a history containing one complete selected parse-success attempt plus an unrelated incomplete prior/retry attempt can satisfy the selected-attempt predicate, provided the selected attempt's own sequence is valid.

## Consequence

The gate establishes completeness of the declared winner, not completeness of the full retry lineage. For a future acceptance path that claims all attempted provider calls are accounted for, this is insufficient: an omitted terminal event or abandoned attempt could coexist with selected success and escape this gate. This is a contract coverage gap in the isolated candidate, not evidence of live runtime behavior.

## Integration requirement

At the orchestration acceptance boundary, require a closed attempt ledger: every minted invocation must have exactly one entry, ordered phase events, and one terminal disposition; retries must have explicit selection/abandonment reasons; selected success must be linked to that complete ledger. Add adversarial tests for (a) complete winner + unfinished other attempt, (b) orphan phase from nonwinner, (c) multiple terminal/entry histories, and (d) winner record not present in orchestration retry ledger. Fail closed when the claimed full retry set is incomplete.

## Safety

Candidate-only audit. No provider/runtime wiring, live traffic, capture execution, production/deployment, credentials, registry, or Gold Star mutation.
