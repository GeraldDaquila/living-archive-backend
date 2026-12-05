# Stage A wiring readiness review — transport-origin attestation

**Status:** candidate-only source review; no runtime implementation change in this document.

## Current exact-head finding

The prototype module `transport_origin_attestation.py` exposes a caller-owned `TransportAttemptCollector`, `TransportInvocation.enter()`, and a single-terminal `finish()` lifecycle. It is currently isolated and not imported by `provider_bank.py`.

The shared `_http_json()` helper constructs the request and deadline, enters `urllib.request.urlopen()`, reads response body, decodes UTF-8, and parses JSON before returning. Adapter callers receive only parsed JSON. A physical transport receipt therefore cannot be joined to downstream adapter output through the existing return value.

## Stage A implementation hazards

1. **Lifecycle is earlier than response-body completion.** A 2xx response header is not equivalent to a completed response body. The prototype collector's one-terminal-per-attempt contract cannot currently record both header arrival and a later body-read timeout. If the terminal event is marked `RESPONSE_RECEIVED` at header arrival, a subsequent body failure is unrepresentable and risks false success evidence.
2. **JSON parse is downstream.** A valid HTTP response with malformed JSON is a transport response, but a parsed adapter output does not exist. The receipt needs a separate parsing/extraction result linked to the attempt, not a rewritten transport disposition.
3. **HTTPError may be a response.** urllib raises `HTTPError` for non-2xx status and also exposes a readable body. This should be a terminal HTTP response event; body-read failure belongs in a distinct stage.
4. **Observer failure must not mask provider failure.** Diagnostic record writes must be best-effort or explicitly fail closed only for attestation acceptance—not replace the provider's original exception, return shape, or retry behavior.
5. **No global correlation.** Caller-owned contexts must be passed to each adapter/recovery invocation; a ContextVar or global “last ID” can cross-bind concurrent calls or nested recovery.
6. **Recovery is multiple physical calls.** OpenRouter nested request paths may call the helper more than once; each physical entry must mint an ID. Route acceptance binds only the selected successful parsed output.
7. **SDK retries remain separate.** Groq's SDK seam needs a distinct contract. If internal retries are not surfaced/bounded, one adapter call cannot be asserted as one physical transport attempt.
8. **No secrets in receipt.** Do not retain prompt, output, auth headers, API key, raw exception text, or full URL. Restrict receipt fields to opaque ID, normalized provider/model/adapter/operation, bounded phase/disposition, and validated status/category.

## Required design refinement before wiring

Separate the event model into:
- **Transport attempt lifecycle:** entered → one terminal transport result (response status known, or timeout/network failure before response).
- **Response-body lifecycle:** complete / body-read failure, associated with the same attempt ID.
- **Decode/parse lifecycle:** decode and JSON parse outcomes, associated with the same attempt ID.
- **Adapter extraction and Provider Bank acceptance:** output digest plus validation state, still separate from transport evidence.
- **Route selection and capture acceptance:** bind the exact selected output digest and attempt ID; do not promote any earlier stage into end-to-end proof.

The event collector should validate ordered stages without mutating earlier terminal records. Existing prototype semantics should remain stable until a separately reviewed versioned migration adds these stages.

## Mock-only test requirements

- 2xx headers followed by successful body; 2xx headers followed by body timeout/read error.
- HTTPError with readable body and HTTPError with body-read failure.
- Network failure before response; timeout before response.
- Invalid status metadata; malformed JSON after a successful body read.
- Adapter extraction failure and contract-invalid output after valid JSON.
- Two sequential OpenRouter attempts with distinct IDs and only the selected attempt linked to route output.
- Concurrent requests with independent contexts; deliberately interleaved event order.
- Observer/collector failure leaves original provider result/exception untouched.
- Preflight/quota/config rejection emits no attempt.
- Gemini image asset request is not recorded as model-generation transport.
- Capture rejects a route-only ID, an unselected attempt, duplicate/stale IDs, output-digest mismatch, and missing downstream stage evidence.

## Gate decision

Do not wire the current one-terminal prototype directly around `urlopen`: it cannot accurately represent header success followed by body failure. Refine the versioned event schema and tests first, then implement the explicit context/result propagation with mocked adapters. No production or live capture work is authorized by this candidate review.


## Exact-head Stage A implementation checkpoint — 2026-12-04

Reviewed implementation and test files at candidate head `342b90611fc1afbb4292c63f0c56291f2f39b935`:

- `transport_stage_a_lifecycle.py` implements per-attempt sequence and identity validation; response status; body progress; body complete/failure; decode and parse complete/failure; atomic rejection; and digest/byte-length continuity from completed body to decode and decode to parse.
- `tests/test_transport_stage_a_lifecycle.py` includes monotonic partial-body progress, body-failure terminality, no decode after body failure, interleaving, sequence gaps, non-2xx response evidence, and altered digest/length rejection for both successful and failed decode/parse milestones.
- Parse-complete state is explicitly documented as neither adapter acceptance nor Provider Bank success.

This closes the previously recorded Stage A schema refinement gap. It does not change the original trust limitation: the collector accepts caller-submitted events and cannot authenticate physical transport origin.

## Remaining mock-only next gate

The next isolated work item is to connect Stage A's parsed outcome to a distinct mock adapter-extraction and Provider Bank acceptance contract, without merging the event models or claiming actual transport provenance. Require:

- a unique attempt ID and provider/model identity across lifecycle and extraction result;
- extraction outcome bound to parse-complete evidence, with explicit transform identity;
- exact extracted output bytes and independently recomputed digest/length at the mock consumer;
- selection of one completed attempt only, with retries remaining distinct;
- rejection of acceptance for body/decode/parse failure, incomplete lifecycle, unselected attempt, changed bytes, or identity mismatch;
- observer/verifier failure does not rewrite or mask the provider callback's original result or exception;
- all records payload-free except test fixtures deliberately holding bytes at the mock consumer boundary.

No real adapter instrumentation, Provider Bank runtime wiring, live traffic, capture, routing/retry/quota/timeout change, production change, deployment, or activation is authorized by this refinement.
