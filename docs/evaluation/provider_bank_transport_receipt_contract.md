# Provider Bank transport receipt contract (evaluation-only)

## Purpose
Define bounded evidence emitted at the shared outbound HTTP transport seam for explicitly opted-in matched-pair capture. This contract is diagnostic and must not influence visitor response generation, provider arbitration, retries, quotas, or fallback behavior.

## Receipt fields
- capture-arm correlation, selected operation, and provider/model identity
- selected Provider Bank provider and model
- transport outcome: not_started, request_prepared, http_response_received, http_error, network_error, timeout, or malformed_response
- HTTP status when a response exists
- provider request identifier only when extracted from a documented response header and normalized to a bounded opaque string
- response-body SHA-256 digest; never include response body or prompt text
- elapsed milliseconds, bounded error category, and receipt schema version

Do not record credentials, authorization headers, full headers, prompts, answers, visitor data, or arbitrary exception text.

## Evidence levels
1. Provider Bank adapter receipt: adapter call entered/returned or errored. Does not establish HTTP transport.
2. HTTP transport receipt: request entered the transport and an HTTP response/status or bounded transport failure was observed. This is stronger local transport evidence, not provider-independent authentication.
3. Provider-reported request ID: trace metadata supplied by the remote endpoint. It is not a signature and does not independently authenticate provider execution.
4. Independently authenticated upstream invocation: requires provider-signed or separately trusted transport evidence. This contract does not claim that level.

## Fail-closed capture attribution
A matched-pair arm may be described as HTTP-transport-observed only when its receipt correlates to the exact arm/operation and records request_prepared plus a terminal HTTP response or transport outcome. Missing, mismatched, duplicate, or malformed receipts do not count. Adapter response provenance alone must not be upgraded to HTTP-observed status.

## Test requirements
- mock successful HTTP response and assert status, bounded request ID, digest, and correlation
- HTTP error status captures status but excludes error body
- network error and timeout produce bounded categories, no raw exception strings
- missing request ID is permitted; arbitrary headers are never serialized
- observer disabled in ordinary runtime; enabled only by evaluation harness
- observer exceptions do not alter provider call results
- no changes to provider selection, routing, retries, quota, or production visitor behavior

## Implementation status
The Provider Bank seam, synthetic observer tests, and matched-pair capture script implement arm-scoped receipt collection and fail-closed validation. Capture requires exactly one prepared marker and one successful HTTP 200 terminal receipt matching the capture arm, selected provider/model, and operation. This remains local transport evidence, not independently authenticated upstream execution or semantic certification. No live provider call, paid capture, deployment, candidate activation, or registry mutation is authorized by this document.


## Receipt observer scope

The optional sink is stored in a Python execution-context variable, not a process-global mutable slot. Capture code should install it with `http_transport_receipt_scope(sink)` around the evaluation operation. This isolates concurrent request/task contexts and resets automatically when the scope exits. The initial `request_prepared` event records local request construction only; it does not prove that `urlopen` ran, a socket connected, or the upstream provider received the request.


## Current capture lane eligibility
The matched-pair HTTP-receipt capture harness consults Provider Bank's adapter-dispatch evidence declaration rather than directly inferring support from a provider/vendor name. The declaration maps Provider Bank adapter entrypoints (`_groq`, `_gemini`, `_compatible`, `_workers_ai`) to evidence modes; Groq's SDK adapter declares `sdk_uninstrumented`, while adapters using the shared `_http_json` seam declare `shared_http_json_receipt`. Unknown lane-to-adapter mappings and evidence modes fail closed. The declaration is kept adjacent to the Provider Bank dispatch mapping and must be updated alongside any adapter transport change. Eligible lanes must pass the harness's generation-configuration fingerprint and emit exactly one arm/operation/provider/model-matched prepared marker plus one HTTP 200 terminal receipt. This is an evidence coverage restriction for this harness only; it does not remove any lane from Provider Bank eligibility or affect normal routing. A future adapter may change mode only when it implements and tests the same receipt contract.
