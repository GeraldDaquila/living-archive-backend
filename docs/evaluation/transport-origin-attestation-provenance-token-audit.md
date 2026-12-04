# Provenance-token audit — transport-origin attestation prototype

**Reviewed candidate head:** `6aef7df1d8e33b1f6362bdaebeb9fb58fbf29382`
**Scope:** isolated prototype only; no Provider Bank wiring or live transport.

## Finding

`TransportPhaseCollector` checks that a later event carries the same `_provenance_token` object stored from its entry event. This is useful for accidental cross-lifecycle mismatch detection, but it is not an authenticated or unforgeable proof that the entry was minted by a particular `TransportInvocation`.

The `TransportAttestation` dataclass is publicly constructible. A caller can provide an arbitrary non-null token on an `ENTERED` record, submit it to a fresh collector, then construct subsequent records with that same token. The collector accepts the sequence if its ordinary event/state checks pass. A caller who obtains a token from one lifecycle can also reuse it to fabricate records with matching ID and provider/model fields; identity collision checks catch some combinations, but do not turn the token into a trusted provenance credential.

## Interpretation

- The token is a local continuity marker, not a cryptographic signature, trusted capability, or proof of physical transport entry.
- The collector validates state transitions and consistency of submitted records; it cannot independently establish that an event came from the real adapter or that an actual network call occurred.
- This limitation is consistent with the module's stated prototype/mock-only boundary. Do not use collector output as real transport-origin evidence or provider receipt.

## Safe follow-on design

Before any real adapter wiring, choose one of these explicit models:

1. **Observational event model:** treat records as caller-supplied diagnostics, and label the verifier strictly as consistency validation, never provenance authentication; or
2. **In-process capability model:** have a trusted lifecycle owner mint/register attempt handles, expose only controlled append methods, and reject raw externally constructed entry records. Document that this only reduces accidental/malicious in-process fabrication and is not cryptographic proof against code running in the same process.

For either model, the downstream verifier must bind the attempt to actual transport entry through independently controlled adapter instrumentation, body/decode/extraction outcome, selected output digest, route selection, and capture acceptance. Tests should explicitly demonstrate arbitrary-token construction and assert the intended limited semantics.

## Status

Audit note only. No code, provider calls, capture run, production branch, deployment, or registry mutation. Existing mock tests remain evidence of prototype contract behavior, not physical transport provenance.
