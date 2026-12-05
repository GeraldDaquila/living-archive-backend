# Capture-consumer readiness boundary audit — 2026-12-05

## Scope

Source audit of the candidate-only capture contract, selected-output gates, and `transport_mock_consumer_receipt.py` at prior head `b96a20e2b3330a73a3b8dbdbbfe1719fd2d55d0c`. This note records evidence boundaries; it does not add runtime wiring or authorize provider/capture execution.

## Confirmed separation of stages

The candidate currently models distinct stages: transport lifecycle declarations, selected-attempt record, parsed/extracted output binding, exact-byte digest evidence, Provider Bank acceptance flag, and a mock consumer-issued receipt. The capture contract explicitly requires a later route/capture verifier to bind the physical attempt ID, selected output digest, and capture acceptance; it also states that this migration is not implemented.

The mock consumer hashes bytes passed as `actual_input`, then issues a local receipt. Its issuer-instance membership and one-shot replay set prevent basic receipt substitution/replay inside that single in-memory test object. They do not prove that the supplied bytes were actually consumed by Provider Bank, that the invocation ID came from physical transport, or that a durable capture system stored/verified the receipt.

## Readiness conclusion

**Candidate mock acceptance is not capture acceptance or release readiness.** No evidence in the reviewed files establishes a production capture verifier consuming this mock receipt, a durable capture record, or a complete runtime adapter → Provider Bank → route receipt → capture association. The mock receipt remains a test-only consumer boundary, with caller-supplied identity and bytes.

The existing capture-contract document describes the missing migration requirements: reject missing/duplicate/stale/cross-request/mismatched attempt references, unselected retries, non-success transport, and digest mismatch; bind exact selected output and capture acceptance; retain caller-owned context rather than process-global last-attempt state.

## Audit decision

No concrete defect in the isolated mock receipt issuer/replay checks was found in this pass. No code change is warranted merely to repeat existing consistency checks. This checkpoint adds an explicit readiness distinction and records the remaining integration gate.

## Safety and verification boundary

- Candidate branch only; PR remains draft/open/unmerged.
- No `provider_bank.py` wiring, real provider calls, capture execution, Render, production branch, credential, registry, or Gold Star changes.
- This document is a source audit, not a test result. Exact-head CI must be checked separately after this documentation commit.
- Existing green mock/prototype workflows validate their declared offline contracts only. They do not prove physical transport origin, real Provider Bank consumption, durable capture acceptance, or release readiness.
