# Transport observer fail-open behavior and downstream acceptance audit — 2026-12-05

## Scope

Reviewed `execute_mockable_transport` and both transport collectors plus selected-attempt/output validators at candidate head `d53df93e8f62428417de89facf88399d0459cb14`. Offline prototype source only.

## Behavior

`execute_mockable_transport` records entry and transport outcomes through a best-effort helper that catches any collector exception and suppresses it. It then preserves the transport callable's return value or original exception. This is deliberately non-interfering instrumentation: observer failure does not change normal provider-call behavior.

The source comments correctly say that a missing record must cause downstream attestation acceptance to fail closed. The selected-attempt validator requires a complete exact lifecycle sequence, so an incomplete/absent record is rejected when that validator is actually used.

## Boundary / risk

The helper itself is not an attestation acceptance gate. If a future runtime integration were to treat a successful provider return as sufficient and skip the selected-attempt/receipt verifier, collector failure could silently leave the provider result un-attested. The current module is isolated and not wired into Provider Bank, so no live behavior defect is established.

## Recommendation

Keep observer instrumentation best-effort and non-invasive, but make the future integration contract explicit: every capture/attestation acceptance path must require and verify the collector's complete evidence, and must reject when collector evidence is missing, partial, mismatched, or observer collection failed. Add integration tests for collector exceptions on entry, response, body, decode, and parse events, proving normal adapter behavior remains unchanged while acceptance fails closed.

## Safety

No runtime wiring, provider calls, capture execution, production/deployment, credentials, registry, or Gold Star changes.
