# Exact-byte selected-output gate

Added `transport_selected_output_bytes_gate.py` as a strict, additive candidate gate. It composes the prior selected-attempt/output consistency checks with `OutputBytesEvidence` and recomputes SHA-256 over the exact `bytes` payload presented at acceptance. It rejects changed bytes, fabricated digest-only output records, cross-invocation evidence, and implicit text conversion.

Five adversarial tests cover valid acceptance and those rejection cases.

## Limits / next integration gate

This is still a caller-invoked contract utility. It does not prove the caller supplied the physical provider response bytes or that Provider Bank's real acceptance path calls this validator. `adapter_extraction_complete` and `provider_bank_accepted` remain caller booleans in the earlier contract. The next meaningful step is mock-only integration through an adapter extraction seam and acceptance consumer, then exact-head CI. No live provider wiring is authorized by this prototype.
