# Route receipt and capture consumer correlation gap — follow-on audit (2026-12-05)

## Scope

Re-read the capture contract and matched-pair consumer audit alongside the composite mock adapter/consumer harness at candidate head `d90fb0f52d117cd3ea5b904e928f56e1110c01cd`. Documentation-only candidate audit.

## Confirmed architecture

The capture consumer currently observes two separate evidence streams:
- provider-boundary diagnostic events, selected by expected operation and successful provider-response outcome;
- route-level success receipt with provider/model, route invocation ID, and response digest.

The existing verifier checks LLM provenance and provider/model agreement. The capture contract itself states that the route invocation identity is generated at route success/return, not at physical provider transport entry.

The composite mock harness strengthens fixture consistency by checking selected invocation/provider/model/transform and output digest/length across adapter result and consumer receipt. Its consumer still receives `result.extracted_bytes` directly as `actual_input`; it does not observe Provider Bank's actual call-site bytes or durable capture storage.

## Precise remaining gap

There is no audited runtime correlation key shared across:
1. physical HTTP/SDK entry and its terminal disposition;
2. the actual response body and canonical parse/extraction operation;
3. Provider Bank's real consumed input;
4. route-selected answer/output digest;
5. capture consumer's durable accepted record.

Consequently, current boundary diagnostics, route receipt, and composite mock receipt are individually useful but cannot be composed into physical transport-origin proof. A route success identifier or caller-supplied mock invocation must not be relabeled as a network-entry identifier.

## Gate for future implementation

Implement only after a separate runtime migration review:
- caller-owned, request-scoped attempt context; no process-global last-attempt state;
- unique opaque ID at each actual HTTP/SDK entry, including every retry;
- explicit terminal transport result distinct from parse/extraction and Provider Bank acceptance;
- actual canonical extraction function and digest over its returned bytes;
- instrumentation at Provider Bank's actual input-consumption boundary;
- route/capture propagation with strict fail-closed correlation and durable capture receipt;
- offline adversarial tests for concurrency, retries, dropped/duplicate/stale IDs, parse mismatch, provider contract rejection, observer failure, and capture rejection.

## Decision and safety

No new runtime defect established; no production patch warranted. Keep the mock harness as offline contract evidence and label its claims precisely. No live provider traffic, capture run, provider wiring, production branch, credentials, Render, registry/Gold Star changes, deployment, or activation.
