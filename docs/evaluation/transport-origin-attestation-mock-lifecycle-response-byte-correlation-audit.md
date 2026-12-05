# Mock adapter lifecycle-to-response-byte correlation audit — 2026-12-05

## Scope

Candidate-only review of `transport_mock_adapter_acceptance.py`, `transport_origin_attestation.py`, and the additive byte-evidence gates.

## Finding

`run_mock_adapter_acceptance` receives `response_bytes` as caller-supplied fixture input, then independently synthesizes a successful `TransportPhaseCollector` history (entry → 200 response → body complete → decode complete → parse complete). The lifecycle events contain provider/model/status and local provenance token, but no response-body digest or byte count that binds the lifecycle's body-complete milestone to the supplied `response_bytes`.

The later `AdapterByteBinding` does recompute a digest over the fixture response and extracted bytes, and the output byte gate recomputes over the bytes passed as `accepted`; however, these are separate local checks. Nothing demonstrates that the bytes hashed by the adapter binding were actually read from the response associated with the recorded transport lifecycle. The harness explicitly accepts caller-supplied mock response/extracted/bank bytes and describes itself as a model, not physical-origin proof.

## Consequence

The mock harness can prove internal agreement among fixture bytes, declared transform binding, selected-output evidence, and a synthetic lifecycle. It cannot establish transport-body provenance or prove an actual extraction function consumed the response. This is an expected mock limitation, not a production defect.

## Integration contract

Future real-adapter acceptance should produce a controlled body receipt directly from the response stream, bind body-complete byte count/digest to the same invocation token and collector lifecycle, pass those exact bytes into the executed extraction function, and internally hash the exact canonical output at the Provider Bank call boundary. Reject separately supplied or reconstructed evidence that cannot establish this chain. Add adversarial tests with unrelated response fixtures, altered body bytes, and event/output receipts cross-wired between invocations.

## Safety

Candidate-only audit documentation. No runtime wiring, live transport/provider call, capture execution, production change, deployment, credentials, registry, or Gold Star mutation.
