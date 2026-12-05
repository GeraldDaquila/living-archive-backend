# Transport-origin attestation: capture contract and migration boundary

## Scope and safety

This is a candidate-only contract note for PR #2597. It does not modify Provider Bank, capture scripts, production branches, live provider calls, registry/Gold Star records, or Render. It is not evidence that runtime transport instrumentation exists.

## Current receipt layers (audited)

The current evidence chain is not end-to-end:

1. `_http_json` returns decoded JSON after `urlopen`, body read, UTF-8 decode, and JSON parse. It does not return a physical transport attempt ID.
2. Provider adapters extract response text / metadata and return the existing Provider Bank result.
3. Provider Bank's boundary diagnostic records provider, model, operation, and outcome; it is not a physical transport receipt.
4. The route receipt currently has an `invocation_id` and response digest, but its invocation identity is generated at route success/return rather than at provider transport entry.
5. Capture checks route receipt, selected provider/model, answer digest, and LLM provenance. These checks cannot independently establish physical transport entry or connect that entry to parsed output.

Therefore, route receipt success must not be described as transport-origin proof until the adapter-to-route-to-capture link is implemented and independently verified.

## Proposed typed transport evidence

Each actual provider generation transport entry should mint one opaque ID immediately before the physical HTTP/SDK call. The event sequence should be:

- `entered`: ID, provider, model, adapter, bounded operation identifier.
- exactly one terminal event: disposition and, only when known, HTTP status / response-received boolean.
- response parsing and adapter extraction are later outcomes, associated with the same attempt ID but not folded into the transport disposition.
- Provider Bank acceptance, selected route output, and capture acceptance are later distinct records.

No receipt may contain prompts, response text, authorization headers, API keys, full request URLs, raw exception strings, or user content. Exception text must not be copied into a diagnostic receipt.

## Binding contract

The selected successful route receipt should reference:

- request-scoped capture/operation ID;
- provider, model, and adapter;
- exact physical transport attempt ID;
- terminal disposition indicating successful HTTP/SDK response;
- parsed adapter output digest and extraction/contract status;
- route-selected output digest;
- capture acceptance result.

Verifier must fail closed for missing, duplicate, stale, cross-request, mismatched provider/model/operation, unselected retry, non-success terminal state, or digest mismatch. The selected route receipt may refer to only one attempt; recovery attempts remain separate and ordered.

## Integration stages and test gates

### Stage A — HTTP transport seam

Instrument `_http_json` around the actual `urlopen` entry, preserving existing return/exception behavior. Return or pass attempt metadata through an explicit caller-owned context; do not use process-global “last attempt” state. Cover Gemini, OpenAI-compatible adapters, OpenRouter recovery, and Workers AI. Every recovery physical call receives a distinct ID.

### Stage B — SDK seam

Instrument Groq at `request_client.chat.completions.create(**kwargs)`. Preserve the explicit `max_retries=0` behavior when timeout-bounded options are available. If the SDK can perform hidden retries, the evidence must not claim one ID equals one physical attempt unless retry policy is bounded and test-proven.

### Stage C — output propagation

Carry attempt references beside parsed adapter output internally. Preserve public response shapes unless a separately reviewed contract migration is approved. Ensure parse errors, empty content, and extraction errors retain diagnostic attempt references without becoming success receipts.

### Stage D — route and capture verifier

Migrate the route receipt to bind exact selected output and transport attempt. Extend capture verification to require the complete link, not merely provider-boundary or route-return evidence. Keep all capture runs mock-only until this gate passes.

### Mock-only adversarial matrix

- HTTP success; body read timeout after headers; timeout before response; network error; HTTPError; redirect/unexpected status.
- malformed JSON and malformed provider schema after successful HTTP response.
- OpenRouter primary failure then recovery success: two IDs, correct order, only selected output bound.
- Gemini and Workers extraction failure; successful extraction.
- Groq bounded zero-retry and separately modeled hidden-retry behavior.
- concurrent calls with caller-owned contexts do not cross-bind.
- preflight/quota/credential denial mints no transport ID.
- Gemini image fetch is excluded from model-generation attempt.
- observer/collector failure cannot alter normal provider result or leak secrets.
- capture rejects route-only identity, mismatched IDs, stale/duplicate attempts, mismatched provider/model/operation, missing output digest, and non-selected attempt.

## Acceptance status

The isolated prototype suite passed 35 tests on PR head `f6d50992d68ab07dffab8b68eb02cc1948c49ace` (Actions run 47273336674). This confirms prototype lifecycle rules only. Adapter integration, parsed-output association, route migration, capture-verifier migration, and end-to-end acceptance remain unimplemented and unverified.
