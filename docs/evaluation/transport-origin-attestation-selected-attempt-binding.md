# Explicit selected-attempt binding checkpoint

The transport lifecycle collector preserves independent attempt histories, but it does not declare a retry winner. This checkpoint adds a separate candidate-only `SelectedAttempt` decision record and validator.

## Contract

A winner must be explicitly named by invocation ID, provider, model, and a non-empty selection reason code. Its own event history must be exactly entry → successful response → body complete → decode complete → parse complete. The validator rejects absent IDs, provider/model mismatch, and failed or incomplete histories. It does not infer selection from ordering, last attempt, or success alone.

## Integration boundary

Selection is an orchestration assertion, not proof that a route policy was correct or that a digest/output belongs to the selected attempt. The next adapter design must carry the selected invocation identity through extraction, output hashing, Provider Bank acceptance, route receipt, and capture verifier. Selection record and acceptance record must be checked together in the final gate.

## Tests and limits

Added `transport_attempt_selection.py` and `tests/test_transport_attempt_selection.py` covering explicit valid winner, unknown ID, provider/model mismatch, timeout winner, empty reason, and distinct failed/successful retries.

GitHub source/test edits only. Local tests not executed; exact-head Actions must be checked. No provider adapter, real transport, retry orchestration, capture, production branch, Render, credentials, traffic, registry, policy, or activation modified.
