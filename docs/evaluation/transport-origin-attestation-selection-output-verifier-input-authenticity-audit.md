# Selected-attempt and output-acceptance verifier input authenticity audit — 2026-12-05

## Review scope

Candidate head `d53df93e8f62428417de89facf88399d0459cb14`, source modules `transport_attempt_selection.py` and `transport_output_acceptance.py`.

## Finding

Both validators accept a caller-provided iterable of `TransportAttestation` records and validate their values/order, but neither requires those records to be the output of a `TransportPhaseCollector` that accepted the lifecycle. Since `TransportAttestation` is publicly constructible, a caller can fabricate a complete expected sequence with arbitrary invocation ID/provider/model/status values and pass it to the selection validator.

The output-acceptance record is also a public caller-constructed dataclass: its SHA-256 field is format-checked but not recomputed from canonical output bytes, and its `adapter_extraction_complete` / `provider_bank_accepted` flags are declarations rather than independently observed receipts. The function docstring explicitly leaves digest meaning to the integration adapter and disclaims payload-byte verification.

## Interpretation

These are valid offline contract predicates over supplied claims, not authenticated evidence validators. They do not establish that a real transport ran, that the event history was collector-validated, that the claimed output digest corresponds to actual bytes, or that Provider Bank consumed and accepted those bytes. This is consistent with the prototype's stated isolation; no live defect is established.

## Future integration requirement

Acceptance must consume a controlled, immutable verifier result issued only after:
1. a lifecycle collector validates the actual adapter-bound event stream and token provenance;
2. selected invocation is bound to the orchestrator's retry/selection record;
3. output digest is computed internally over exact canonical bytes at the Provider Bank call boundary;
4. extraction and Provider Bank acceptance are observed through non-caller-forgeable receipts;
5. capture durability is separately confirmed.

Adversarial integration tests should attempt fabricated events, arbitrary invocation IDs, mismatched output bytes/digests, forged booleans, and bypass of collector snapshots. All must fail closed.

## Safety

Candidate-only source audit. No runtime wiring, provider calls, capture execution, production/deployment, credentials, registry, or Gold Star mutation.
