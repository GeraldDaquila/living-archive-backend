# Consumer-owned receipt and output-binding trust seam audit — 2026-12-05

## Scope

Source review of the candidate-only consumer receipt, composite acceptance, and injected mock pipeline modules at branch `diagnostic/transport-origin-provider-attestation-20261204`. Exact-head workflow for commit `89a8fd54e7fe9a64170934d14923482dda3ba5a7` completed successfully as run `47458570265` (all 17 workflow steps green).

## Verified mock contract

The mock consumer receives exact `bytes`, recomputes SHA-256 and length, and creates a receipt binding invocation, provider, model, transform ID, length, and digest. The composite adapter-to-consumer harness checks those receipt fields against the selected adapter result, then validates the receipt through the issuer instance. Issuer membership uses object identity and a local replay set. Tests cover altered bytes/digest/length, cross-attempt and transform mismatch, foreign issuer, unissued receipt, duplicate minting, and replay.

The injected mock pipeline separately hashes response/extracted byte values and enforces exactly one accepted selected attempt at the end of history. It hands accepted bytes to the consumer receipt harness in the composed test.

## Trust gap remains by design

These are deterministic mock contracts, not trusted Provider Bank provenance:

- The consumer's issuer registry and one-shot replay tracking are process-local and non-durable.
- Receipt objects and fields are publicly constructible/replaceable; issuer object identity is an in-process test guard, not cryptographic authenticity.
- Receipt IDs are sequential mock labels, not unpredictable IDs, signatures, MACs, or durable database keys.
- The transform ID is an asserted metadata field; this seam does not prove which transform code actually executed or that it produced canonical output from the parsed provider response.
- The injected pipeline accepts caller-supplied callbacks and does not itself capture real transport phases, network bytes, parser input, or Provider Bank storage/acceptance events.
- The receipt hashes the consumer's supplied bytes accurately, but this proves only those bytes were passed to the mock consumer—not where they originated or whether the live bank accepted/stored them.

## Safe next implementation boundary

Do not label or promote these mocks as live evidence. A real evidence contract would need, at minimum:

1. A trusted, runtime-owned transport attempt ID and phase instrumentation created before request execution.
2. A controlled response-body capture point that hashes and counts bytes as actually read, retaining payload only under explicit policy.
3. Decode/parse receipts that bind to that captured body evidence and record the actual consumer input, not caller-asserted matching strings.
4. A bank-owned acceptance record emitted at the real acceptance/storage boundary, binding attempt, provider/model, transform version or code identity, canonical output digest/length, and a durable unique receipt identifier.
5. Validation at a trust boundary that checks issuer/authentication, one-shot or idempotency semantics, and persistence/replay state; a caller-provided dataclass alone must not authorize acceptance.
6. Adversarial integration tests with injected failures and tampering, plus separate authorization/review before any provider or production wiring.

These are design requirements, not implemented or tested capabilities in this branch.

## Decision

Mock consumer receipt and composite tests are internally coherent and green. The remaining open problem is trusted origin and durable bank acceptance lineage, not simple digest comparison. No live-provider integration is justified by this evidence.

## Safety boundary

Candidate branch and PR #2597 only. Keep PR draft/open/unmerged. No provider/runtime wiring, live traffic, capture execution, production changes, deployment, credentials, registry/Gold Star mutation, or activation.
