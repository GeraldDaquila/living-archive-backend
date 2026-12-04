# Transport-origin Provider Bank attestation plan

## Status

Diagnostic candidate only. This plan does not change production routing, provider credentials, retries, quota admission, timeouts, capture execution, candidate activation, or the Gold Star registry.

## Finding

The current route-level `_provider_invocation_id` is generated after successful composition in `provider_bank.py` when constructing the route result. It is not currently minted by the transport entry point. The Provider Bank candidate-boundary observer also emits `attempt_started` and `provider_response` records without an invocation identifier. The matched-pair capture harness separately observes this sink and reads the route-level receipt.

Therefore, route success, adapter-boundary observation, and transport-entry identity are not yet cryptographically or structurally bound to one per-attempt token.

## Required design

1. Mint a random, non-secret invocation ID only when entering a provider transport attempt, after quota admission and credential/configuration preflight.
2. Emit an immutable bounded transport-entry record containing invocation ID, provider, model, operation, and a fixed diagnostic version. Do not include prompts, answers, headers, credentials, endpoint query strings, or arbitrary exception text.
3. Emit exactly one terminal transport disposition for that ID: successful HTTP response received, provider transport error, invalid response, or timeout. A successful HTTP response is not yet a successful model generation; parsed non-empty provider content and Provider Bank contract validation remain distinct states.
4. For Groq, instrument the SDK call site separately because it does not use the shared `_http_json` helper. Do not claim full provider coverage until all configured adapters are covered.
5. Carry the same invocation ID through the adapter result, quota-guarded candidate result, successful route envelope, and capture receipt. Do not generate a replacement ID at the route-return point.
6. Bind the capture receipt to exact provider, model, operation, invocation ID, and output digest. Reject missing, duplicated, mismatched, cross-operation, error-only, or route-only records.
7. Preserve failure distinctions: quota denial before transport has no invocation ID; credential/configuration rejection before transport has no invocation ID; transport entry followed by failure has an ID but cannot satisfy successful-generation attestation.
8. Keep the diagnostic observer optional and fail-open with respect to ordinary application behavior. Observer failures must never change provider routing or answer content.
9. Add deterministic adapter-spy tests for each provider adapter, a missing/dropped/duplicated receipt suite, concurrency isolation, observer restoration, and no-payload/no-secret assertions.

## Explicit boundaries

- Do not modify `main.py`, Render services or environment, deployment configuration, production provider settings, provider quotas, timeout policy, retry policy, Gold Star activation, or registry records.
- Do not run actual provider capture as part of implementation or CI.
- No claim of independent provider execution attestation until each supported adapter has transport-origin coverage and the capture path proves correlation end-to-end.
- PR #2593 remains open and unmerged pending this producer-side evidence review.
