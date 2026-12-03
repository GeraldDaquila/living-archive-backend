# Provider-boundary attribution diagnostic contract

## Purpose
Resolve evaluation evidence blockage by recording whether a real provider/model call occurred, and why the request instead returned deterministic recovery, cached output, or another fallback. This is instrumentation only; it does not improve, route, retry, or activate a candidate.

## Required bounded fields
- `provider_invoked`: true/false, set only from the actual provider adapter invocation boundary (not inferred from response labels).
- `provider_id` and `model_id`: canonical configured identifiers when invoked; otherwise null.
- `invocation_id`: non-secret per-attempt identifier, when available.
- `outcome`: one of `provider_response`, `deterministic_recovery`, `cache_hit`, `provider_unavailable`, `provider_error`, `not_applicable`.
- `fallback_reason`: bounded enum, e.g. `route_not_selected`, `provider_cooldown`, `rate_limited`, `credentials_missing`, `timeout`, `provider_error`, `cache_used`, `deterministic_route`, `unknown`. Never serialize arbitrary provider error text.
- `provenance_source`: `adapter_receipt`, `runtime_route`, or `unknown`.
- `diagnostic_version` and capture/evaluation correlation ID.

## Invariants
1. Set `provider_invoked=true` only after the adapter call is entered; distinguish selection from invocation and successful response.
2. Preserve provider/model identity from the pinned lane through the final answer/capture envelope. Do not reconstruct it from answer content or generic provenance labels.
3. A deterministic or cached response must explicitly report `provider_invoked=false` for that request and a bounded reason; never count it as attributable LLM evidence.
4. Missing, contradictory, or lost invocation receipt fails closed: mark attribution `unknown/invalid`, exclude the case from provider-backed pairs, and preserve the raw disposition without promoting it.
5. Emit one record per request/arm, including errors and fallback paths, so absent events cannot be mistaken for “not invoked.”
6. No prompts, visitor questions/answers, headers, API keys, tokens, arbitrary exception strings, or other visitor/provider payloads in this diagnostic record.

## Acceptance tests
- Adapter spy proves invoked=true only for actual provider call entry; deterministic and cache paths report false.
- Pin-selected provider/model are preserved; no sibling substitution can silently change identity.
- Rate limit, cooldown, missing credentials, timeout, adapter error, deterministic recovery, cache hit, and no-route cases each produce distinct bounded outcomes/reasons.
- Deliberately drop or corrupt the invocation receipt: capture is marked unattributable and excluded, not relabeled.
- Final response provenance and capture diagnostic share the same request/arm correlation ID.
- Diagnostics do not change answer text, provider routing, retries, quotas, timeout behavior, candidate flags, registry state, or production runtime behavior.

## Safety boundary
Diagnostic-only change. No live production `main.py`, Render configuration/deployment, provider secrets, visitor-data persistence, candidate activation, Gold Star registry mutation, or provider capture. Actual implementation should be isolated to the mirror/evaluation capture path and remain opt-in.
