# Provider Bank transport attestation: capture-consumer audit

## Scope and status

Source audit of the isolated transport-origin diagnostic branch. This document maps the matched-pair capture consumer and its current evidence requirements. It does not wire instrumentation, run capture, call providers, change runtime routing, or modify production/deployment.

## Consumer located

- Capture runner: `scripts/capture_gold_star_matched_pairs.py`
- Observer installation: `_install_observers(composition, main_module)`
- Provider boundary sink: `provider_bank.set_provider_boundary_diagnostic_sink(observe_provider_boundary)`
- Route receipt observer: wrapped `composition.route_with_model_bank`, which records `_provider_execution_verified`, `_provider_invocation_id`, provider/model, and response digest.
- Boundary receipt selector: `_matching_provider_receipt(attempts, expected_operation)`
- Receipt verifier: `_receipt_confirms_provider_response(provenance_claims_llm, provider, model, receipt)`
- Existing focused tests: `tests/test_matched_pair_operation_receipt_fail_closed.py` and `tests/test_provider_capture_attestation_verifier.py`

## What the consumer currently establishes

The observer captures bounded fields from provider-boundary records: provider-invoked flag, provider, model, outcome, fallback reason, operation, and elapsed seconds. The route wrapper separately captures the route-level success receipt and answer digest.

The receipt selector requires a provider-invoked successful `provider_response` event for the expected operation. The verifier additionally requires the final LLM provenance claim and exact provider/model agreement. Existing tests cover missing receipts, provider/model mismatch, failed outcomes, non-LLM provenance, and operation-specific matching.

## Remaining attestation gap

The successful boundary event and route-level `_provider_invocation_id` are observed as separate records. The current selector/verifier does not require a shared transport-origin invocation ID, does not correlate a specific physical transport attempt to the parsed output digest, and cannot disambiguate multiple attempts under one route (including OpenRouter recovery retry).

Therefore this consumer currently supports provider boundary corroboration, not end-to-end transport-origin attestation. A route-success ID must not be retroactively described as an ID minted at network entry.

## Required migration contract

Before capture can claim transport-origin attestation:

1. Each actual provider transport attempt must mint a unique opaque ID at its real network/SDK entry, after preflight and before request execution.
2. The ID and provider/model/operation/attempt index must propagate from adapter boundary through terminal transport disposition, adapter parsing, route result, and capture receipt.
3. Each physical retry gets a distinct transport ID; the route/capture record may reference an explicit ordered attempt set, but must not collapse attempts or imply the failed attempt succeeded.
4. Capture acceptance must reject missing, duplicated, mismatched, or route-only IDs and bind the accepted attempt to provider/model/operation, successful terminal disposition, parsed-output digest, and route contract result.
5. HTTP response, valid JSON, non-empty provider content, Provider Bank contract acceptance, and capture acceptance remain separate evidence states.
6. Tests must include multi-attempt routes, error-then-recovery, malformed/empty responses, contract rejection after HTTP success, concurrency isolation, missing/dropped/duplicate IDs, observer failure, and privacy constraints. Use mocks only.
7. Adapter inventory and coverage checks must include shared HTTP, Groq SDK, and any gateway or alternate dispatch path before claiming full coverage.

## Release and safety gate

This consumer audit is documentation-only. No live provider requests, actual paired capture, credential access, quota/retry/timeout changes, registry or Gold Star writes, Render changes, or production promotion are authorized by this work. The diagnostic PR remains draft and unmerged pending end-to-end implementation, deterministic tests, CI evidence, and separately authorized capture planning.
