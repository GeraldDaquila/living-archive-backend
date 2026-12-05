# Cross-module accepted-output semantics audit — 2026-12-05

## Scope
Read-only source/test audit at candidate PR #2597 head `e147beeef66ab5cd062ae9488776706bd34091ac`. Reviewed the output-acceptance contract, exact-byte evidence helper, selected-output gates, adapter response/extraction binding, mock adapter acceptance harness, injected pipeline, and mock consumer receipt tests.

No Provider Bank/runtime wiring, provider traffic, capture, production branch, deployment, or credential changes.

## Vocabulary reconciliation

The files currently model four different byte/evidence meanings:

1. **Transport response bytes**: raw bytes supplied by the mock transport / represented as response digest and length.
2. **Adapter-extracted canonical bytes**: explicit `extracted_bytes`, bound to response bytes by `AdapterByteBinding` and a caller-declared `transform_id`.
3. **Consumer input bytes**: the exact bytes independently supplied as `actual_input` to `MockProviderBankConsumer.accept()`; that consumer computes its own digest and emits an in-memory mock receipt.
4. **Accepted selected output**: the selected-output gate validates the chosen invocation, the acceptance record, output digest, and bytes supplied to the gate. The injected pipeline's acceptance callback must return literal `True`, and its result recomputes selected digest/length against returned accepted bytes.

These are not interchangeable. A digest over response bytes does not attest extracted bytes; an adapter extraction binding is not a Provider Bank receipt; a receipt over consumer input is not physical transport provenance or durable capture acceptance.

## Findings

### A. Exact-byte recomputation exists in the additive gate
`attest_output_bytes` computes SHA-256 and length over explicit bytes. `validate_output_bytes_evidence` recomputes over bytes supplied at validation. `validate_selected_output_bytes` additionally binds that evidence to selection, acceptance, and output identity/digest. Tests cover changed bytes, fabricated output digest, cross-invocation evidence, and non-bytes input.

Therefore the narrower statement “the output acceptance contract checks digest syntax only” remains true for `validate_output_acceptance` alone, but is incomplete when describing the later additive exact-byte gate. The latter recomputes digest over caller-supplied bytes; it still cannot prove the bytes were supplied by a trusted adapter or actually consumed by Provider Bank.

### B. Adapter-to-acceptance and consumer-receipt seams are not composed
`run_mock_adapter_acceptance` computes adapter response→extraction binding and byte evidence, then constructs `OutputAcceptance(..., adapter_extraction_complete=True, provider_bank_accepted=True)`. Its `bank_bytes` argument is only compared through the exact-byte gate against extracted bytes. It does not call `MockProviderBankConsumer.accept`, obtain a consumer-issued receipt, or validate that receipt as part of the selected-output result.

Separately, `MockProviderBankConsumer` hashes its `actual_input` and tests issuer-instance membership, duplicate minting, exact identity/bytes, and one-shot replay. Those receipt tests are standalone; the receipt is not a field in `MockAdapterResult` and is not consumed by the selected-output/capture contract.

This is a cross-module composition/evidence gap, not a demonstrated runtime defect: both modules clearly label themselves mock-only, and the code does not claim actual Provider Bank acceptance.

### C. The declared transform is metadata, not a checked parser
`AdapterByteBinding` rehashes response and extracted bytes and retains a caller-declared transform ID. It does not execute or independently verify that transform against a parsed response. The mock harness also supplies lifecycle phase events; it does not prove parsed JSON/data structurally produced the extracted canonical bytes.

## Audit decision
No contradiction or unsafe production behavior was found in the documented candidate boundary, and no source patch is justified merely to strengthen a mock claim beyond its scope. The useful next isolated test/design step is a composite mock flow that:

- carries one selected attempt ID across response bytes, parsed representation, adapter canonical extraction, and consumer input;
- explicitly models parsing (or documents parser output as a test fixture rather than proven derivation);
- calls the mock consumer with the exact canonical bytes;
- validates its issued receipt against the selected attempt, provider/model, transform, and consumer bytes;
- makes selected-output acceptance depend on that receipt rather than a hardcoded `provider_bank_accepted=True`;
- adversarially swaps each stage's bytes/identity, forges or replays the receipt, and demonstrates fail-closed behavior.

Even a passing composite test would prove only internal mock composition. Real Provider Bank acceptance still requires trusted runtime consumer instrumentation and an independently authenticated/durable acceptance record; transport-origin authenticity and capture lineage remain separate gates.

## Verification
At this exact head, all six PR workflows are green: prototype tests, objective-integrity matched-pair Provider Bank pilot (contract/harness; live capture skipped), candidate-local matched-pair evaluation (local execution skipped), v487 validation, GitHub QA Consolidation, and Historical test failure inventory. This is offline/candidate validation only, not live-provider proof or release readiness.

PR #2597 remains draft/open/unmerged.