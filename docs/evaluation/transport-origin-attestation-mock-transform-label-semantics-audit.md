# Mock adapter transform-label semantics audit — 2026-12-05

## Scope

Review of `transport_mock_adapter_acceptance.py` and `transport_adapter_byte_binding.py` at candidate head `dd00e79afe04946ed21350e4ffab160c1e7c739b`. This is a candidate-only test-harness audit.

## Source behavior

`run_mock_adapter_acceptance` receives both `response_bytes` and optional `extracted_bytes` from its caller. When extraction bytes are omitted, it simply treats response bytes as extracted bytes. The harness then mints a mock invocation, synthesizes successful response/body/decode/parse lifecycle events, and calls `bind_adapter_bytes` with the supplied payload pair and caller-selected `transform_id`.

The binding validator recomputes response/extracted SHA-256 and length, and checks identity plus transform-label consistency. It does not execute the transform or independently derive extracted bytes from the response. The synthetic lifecycle events likewise are not observations from a transport, decoder, or parser.

## Risk interpretation

The harness has useful mutation detection over its declared mock inputs, but a caller can supply arbitrary response and extraction byte strings together with a matching transform label and obtain internally consistent mock binding evidence. This is expected for a fixture harness, not a live adapter attestation. The word “trusted” in the comment “Simulate a trusted adapter” describes a test assumption, not an enforced trust boundary.

## Recommendation

Keep the mock suite and its current consistency checks. Clarify test naming/documentation if needed to avoid reading it as proof that extraction actually executed. Any future live seam must capture response bytes from the adapter-owned transport, run a canonical extraction function in the same controlled boundary, compute evidence over its actual returned bytes, and issue a receipt from the real acceptance consumer. Tests should inject altered extraction, bypassed transform, stale transform ID, cross-attempt bytes, and parse/extract mismatch.

## Safety

No production code or provider adapter changes; no live traffic, capture execution, Render, credentials, registry mutation, deployment, or activation.
