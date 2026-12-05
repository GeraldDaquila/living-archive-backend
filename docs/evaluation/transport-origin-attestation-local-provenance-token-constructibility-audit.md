# Local provenance-token constructibility audit — 2026-12-05

## Scope

Reviewed `TransportAttestation`, `TransportInvocation`, and `TransportPhaseCollector` in `transport_origin_attestation.py`, plus the selected-attempt validator and tests at candidate head `9215bc2b30323b50dff300e08e1f090414fba8dd`. Candidate-only source audit.

## Finding

The lifecycle collector enforces useful sequence, provider/model consistency, duplicate-entry and terminal-state constraints. The invocation object creates a per-instance object token and its normal event methods preserve that token.

However, `TransportAttestation` is a publicly constructible dataclass. A caller can directly instantiate an ENTERED record with any nonempty invocation ID and a caller-created object as `_provenance_token`, then instantiate subsequent phase records carrying the same object token. The collector's first-event rule only requires a non-`None` token; it does not prove that the token was minted by a genuine `TransportInvocation` or that `enter()` ran at an actual transport call site. The token is local object identity, not a cryptographic or inaccessible issuer capability.

This does not defeat the intended offline lifecycle tests: the module itself says records prove only a local adapter declaration and are not provider receipts. It does mean the term “provenance token” should not be interpreted as unforgeable source authentication or proof of real transport entry.

## Recommendation

Retain the state-machine validation. Keep this boundary explicit in documentation and test names. If runtime trust is later required, the token must be issued and consumed inside a controlled adapter/transport integration boundary, with no public record-minting path treated as authoritative; then test forged event construction, detached token reuse, cross-invocation reuse, and collector injection alongside real call-site binding.

## Safety

No code patch, provider wiring, live request, capture execution, production/deployment, credential, registry, or Gold Star mutation.
