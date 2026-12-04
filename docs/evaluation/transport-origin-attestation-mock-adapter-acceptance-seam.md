# Mock adapter-to-acceptance integration seam

Added `transport_mock_adapter_acceptance.py`, a deterministic, network-free candidate harness modeling the evidence sequence: transport lifecycle → explicit adapter output bytes → digest evidence → selected output acceptance against the exact bytes Provider Bank receives.

Four tests cover matching bytes, changed bytes rejected, explicitly declared adapter transformation bound to the same downstream bytes, and rejection of ambiguous text input.

## Trust and integration boundary

This is mock-only. The harness itself controls its event and byte inputs; it does not prove physical provider response provenance or runtime Provider Bank integration. A real adapter must identify its canonical extraction byte contract, and the actual acceptance consumer must invoke the strict gate on the exact bytes it consumes. No `provider_bank.py` or provider call sites were modified. No network, credentials, production routing, Render, capture, or live traffic involved.


## Adversarial consumer-boundary review — 2026-12-04

Reviewed the public mock pipeline and adapter acceptance harness as candidate test infrastructure, not runtime proof. Additional boundaries to preserve:

- `MockPipelineResult.accepted_bytes` intentionally carries the selected mock payload to its immediate test consumer; payload-free attempt summaries alone do not make the overall result payload-free. Do not persist or log the result object as an evidence receipt.
- Callback exceptions are converted to bounded type-only diagnostics and retried by this mock helper. This is mock harness behavior, not permission to alter a production provider's exception propagation or retry policy. Never reuse this wrapper around live adapter calls without a separate behavior-preservation review.
- The injected pipeline creates an invocation ID before its callback but does not generate Stage A response/header/body/decode/parse events. It therefore cannot be joined to Stage A as if those phases had been independently observed.
- The adapter harness creates lifecycle records itself from supplied mock bytes; its success path is tautological with respect to physical transport origin. Exact-byte checks prove mock input/output agreement only.
- `OutputAcceptance` validates a caller-provided digest's syntax and acceptance flags; it does not independently hash the accepted object or authenticate the acceptance event. The exact-byte consumer gate is the stronger mock seam, but still caller-controlled.

## Decision

No new code wiring is justified from this review. Keep these harnesses explicitly labeled mock/contract-only. Future progress should focus on stronger independent mock consumer ownership and failure-path tests, not a claim that present collectors authenticate transport origin. Real adapter instrumentation remains separately gated and unauthorized here.
