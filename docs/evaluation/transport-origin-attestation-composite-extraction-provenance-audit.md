# Composite mock acceptance: extraction provenance boundary — 2026-12-05

## Scope

Review of `transport_mock_composite_acceptance.py`, `transport_mock_adapter_acceptance.py`, `transport_mock_consumer_receipt.py`, and their tests at candidate head `3e8faed50c359bdd06551a5b3cf0d9d0a1e8fca4`. Candidate-only source audit; no provider runtime or capture integration.

## What composition now verifies

The composite harness runs the mock adapter acceptance contract, passes its `extracted_bytes` to the mock consumer, issues a consumer receipt, and validates that receipt against selected invocation/provider/model/transform plus recomputed byte digest and length. Tests cover identity/transform swaps, forged digest/length, alternate issuer, bank-byte mismatch, and one-shot replay.

This closes the prior isolated-suite composition gap: adapter exact-byte result and consumer-owned receipt are now exercised together in a deterministic mock acceptance path.

## What it does not establish

- `response_bytes` and `extracted_bytes` are test inputs. The harness does not decode or parse a provider response fixture and does not execute a canonical adapter extraction transform.
- `transform_id` is a caller-provided label, not a measured code identity or proof that the named transform generated the output.
- The mock adapter acceptance seam still represents Provider Bank acceptance through a contract flag/result, not an actual Provider Bank call or durable bank-owned acceptance record.
- The selected invocation ID is mock selection metadata; no physical HTTP/SDK attempt ID is propagated into this flow.
- Consumer receipt issuer state and replay guard remain process-local test state.

## Decision

No defect was found in the newly composed mock receipt/identity/digest checks. Do not weaken or duplicate those checks. Keep the next integration gate explicit: controlled parsed-response fixture → canonical extraction under an independently identified transform → exact bytes delivered to a Provider Bank consumer → consumer-owned durable acceptance receipt → selected route/capture verifier. Each link needs separate tests for mismatch, retry, replay, and concurrent request cross-binding.

Passing the composite test suite is mock consistency evidence only, not physical transport-origin proof, real Provider Bank acceptance, durable capture lineage, or release readiness.

## Safety

No `provider_bank.py` wiring, live provider calls, capture execution, Render, production branch, credentials, registry/Gold Star mutation, deployment, or activation.
