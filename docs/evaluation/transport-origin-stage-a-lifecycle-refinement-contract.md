# Stage A lifecycle refinement — schema and adversarial test contract

**Status:** candidate-only design note; no provider runtime wiring.
**PR:** #2597, transport-origin Provider Bank attestation requirements.
**Boundary:** deterministic tests/mock adapter only. This note does not authorize live provider traffic, Provider Bank capture, production integration, deployment, or activation.

## Purpose

The current phase collector distinguishes response headers, complete body, decode, and parse. Its lifecycle remains a consistency validator over submitted records, not authenticated proof of physical transport origin. The next refinement should model each adapter stage precisely without conflating partial body receipt with a completed body.

## Proposed event vocabulary

Each attempt has a stable invocation ID, provider/model identity, monotonic sequence number, and explicit event kind. Events should be created by the candidate lifecycle owner; public raw-record construction remains a documented trust limitation.

1. **TRANSPORT_ENTERED** — recorded immediately before the actual transport call. No response metadata or body bytes.
2. **RESPONSE_HEADERS_RECEIVED** — response object/status/headers available. Record valid HTTP status across the 100–599 range; a 4xx/5xx response is still transport evidence, not transport absence or provider success. Status alone does not establish body or parse success.
3. **BODY_READ_PROGRESS** — optional bounded byte-count milestone; never stores body contents. Progress is diagnostic only.
4. **BODY_READ_COMPLETE** — full response body successfully acquired. Include byte length and a digest only if computed over the exact bytes that will be decoded.
5. **BODY_READ_FAILED** — body acquisition stopped after headers; record a bounded failure category (timeout, read error, truncated stream), explicit observed partial byte count (including zero when no bytes were read), and response status. Count must not be lower than prior progress. Must not claim BODY_READ_COMPLETE.
6. **DECODE_COMPLETE / DECODE_FAILED** — decode outcome tied to the completed body digest/length and same attempt.
7. **PARSE_COMPLETE / PARSE_FAILED** — parse outcome tied to decoded input and same attempt.
8. **ADAPTER_EXTRACTION_COMPLETE / ADAPTER_EXTRACTION_FAILED** — provider-specific extraction/transformation outcome; record identity and exact canonical output digest/length, not payload.
9. **PROVIDER_BANK_ACCEPTED / PROVIDER_BANK_REJECTED** — consumer-owned acceptance outcome tied to invocation ID, adapter output digest/length, and explicit selected-attempt identity.

All records should be payload-free. Do not persist exception strings, secrets, prompt/output contents, response headers wholesale, or credentials.

## Lifecycle invariants

- One entry event per attempt; retries receive distinct IDs.
- Sequence numbers strictly increase within an attempt; global collector order may interleave attempts.
- Every event carries the same attempt/provider/model identity; later-stage status must equal the response status already recorded.
- Body progress is allowed only after headers and before complete/failure. Counts must be nonnegative and nondecreasing.
- Exactly one body terminal outcome: complete OR failed. No decode event follows a failed/incomplete body.
- Decode requires body complete; parse requires decode complete; extraction requires parse complete (unless an explicitly documented adapter contract proves a different input path).
- Provider Bank acceptance requires extraction complete and exact output-byte digest/length revalidation at the consumer boundary.
- Any failure closes the applicable stage; no success milestone may be inferred from a later unrelated event.
- Duplicate, out-of-order, cross-attempt, status-mismatched, digest-mismatched, or post-terminal events reject without mutating collector state.
- Incomplete attempts remain visible and fail closed for successful-output selection.
- Event consistency must never be described as cryptographic or independently authenticated transport provenance.

## Adversarial test matrix

| Scenario | Expected result |
|---|---|
| 2xx or non-2xx headers then body read timeout | BODY_READ_FAILED terminal with observed partial-byte count; no body-complete/decode/parse/acceptance |
| Partial body progress then truncation | Progress retained; failed body outcome; no digest claiming complete bytes |
| Body complete then decode error | Decode failure terminal; no parse/extraction/acceptance |
| Decode complete then parse error | Parse failure terminal; no extraction/acceptance |
| Parse complete then extraction failure | Extraction failure; no Provider Bank acceptance |
| Extracted output bytes changed before acceptance | Consumer recomputed digest/length mismatch rejects |
| Same digest but changed invocation/provider/model | Identity mismatch rejects |
| Acceptance event before extraction complete | Reject; collector snapshot unchanged |
| Body progress after body terminal | Reject; snapshot unchanged |
| Duplicate body-complete and body-failed outcomes | Reject; snapshot unchanged |
| Reordered or duplicated sequence number | Reject; snapshot unchanged |
| 2 attempts interleaved across all stages | Both lifecycles remain isolated and independently valid |
| Caller-created arbitrary token/event chain | May pass consistency checks; explicitly demonstrates non-authenticating model |
| Incomplete 2xx attempt included in selected-output set | Fail closed; cannot be selected as successful parsed output |

## Implementation boundary / acceptance gate

Before coding the schema, settle whether this remains a diagnostic event model or adopts a controlled in-process lifecycle owner. Either approach is local-process consistency only. Actual transport-origin evidence requires instrumenting the real adapter at the call boundary and binding downstream response/body/decode/parse/extraction events to the exact bytes accepted by Provider Bank.

The follow-on implementation must be a separately reviewed candidate commit with deterministic tests and exact-head CI. It must not alter provider routing, retry/quota/timeout policy, capture acceptance, production branches, or live traffic.

## Current evidence

The current prototype's phase collector and tests already cover successful ordered lifecycle, interleaved attempts, headers followed by body-read failure, decode/parse failures, cross-attempt event rejection, and caller-forged-token limitations. This note extends the review contract to partial-body progress and explicit adapter-extraction/Provider Bank acceptance event boundaries; it is a design/test specification, not proof those future events exist.
