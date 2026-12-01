# Safety Cross-Instance Verification Design

**Status:** Design only. Not implemented or production-enabled.

## Current verified boundary

`safety_session.py` signs opaque continuity state using `SAFETY_SESSION_SECRET` (or its compatibility alias). The readiness snapshot performs a local issue/verify round-trip. Existing tests simulate Primary-to-Mirror interoperability by changing the module-level secret inside one Python process. This proves the HMAC contract with matching keys, not a network exchange between independently deployed services.

The production monitor already gates Mirror's push/manual readiness job behind successful Primary readiness. Scheduled monitoring remains Primary-only.

## Security objectives

1. A real Primary process issues a synthetic Safety token and a real Mirror process verifies it.
2. The token and both signing secrets remain inside application processes.
3. No visitor-facing or public readiness route returns a token, signature, secret, or decoded payload.
4. The probe uses fixed synthetic state/question data only; no visitor text or visitor-derived fields.
5. The operation is bounded, read-only, authenticated, short-lived, and fail-closed.
6. Failure never promotes Mirror, changes traffic routing, or changes service topology.
7. Existing visitor Safety behavior and local readiness semantics remain unchanged.

## Proposed protocol

Use two credentials with distinct purposes:

- `SAFETY_PROBE_TRIGGER_SECRET`: GitHub Actions + Primary only. Authorizes the workflow to request a bounded probe.
- `SAFETY_PROBE_PEER_SECRET`: Primary + Mirror only. Authenticates Primary-to-Mirror probe traffic.

Neither credential may equal or replace `SAFETY_SESSION_SECRET`. The visitor session signing secret must never be placed in GitHub Actions.

### Exchange sequence

1. Workflow completes Primary local readiness.
2. Workflow calls a dedicated Primary probe endpoint with a fresh probe ID and timestamp, authenticated by the trigger credential.
3. Primary validates authentication, timestamp, request size/schema, and rate limit.
4. Primary creates a fixed synthetic token in memory with the existing `issue_safety_session` function. It never returns or logs that token.
5. Primary sends the token over HTTPS to a fixed, configured Mirror verifier endpoint. The request is signed with the peer credential over method, exact path, timestamp, nonce, and body digest.
6. Mirror verifies the request signature and freshness, then verifies the token with its own loaded `SAFETY_SESSION_SECRET`.
7. Mirror returns a boolean only; it does not return decoded claims.
8. Primary returns only a sanitized result (protocol version, target identity, boolean) to the workflow.
9. Workflow fails unless explicit cross-instance verification succeeds.

### Proposed endpoint contract (not implemented)

- Primary: `POST /internal/safety/cross-instance-probe`
  - Auth: `SAFETY_PROBE_TRIGGER_SECRET`
  - Input: bounded probe ID and timestamp only
  - Output: protocol version, Mirror identity, boolean result, generic status
  - Token remains in Primary memory and is forwarded directly to Mirror.
- Mirror: `POST /internal/safety/verify-probe`
  - Auth: `SAFETY_PROBE_PEER_SECRET` request signature
  - Input: synthetic token and probe metadata
  - Output: boolean only
  - No persistence of token or payload.

The exact route registration must be reconciled with the existing FastAPI/ASGI and outer request-boundary architecture before implementation. The endpoints must not bypass middleware or enter visitor-facing UI. The Mirror URL must be fixed configuration, never caller-supplied.

## Authentication and replay controls

- Constant-time signature comparison.
- Canonical signature input: method, exact path, timestamp, nonce, SHA-256 body digest.
- Narrow clock-skew window (proposed 60 seconds).
- Cryptographically random nonce; bounded replay cache. If cache durability is unavailable, document that limitation, ensure replay is non-mutating, and rate-limit.
- Reject malformed, stale, duplicate, oversized, missing, or incorrectly signed requests before operational processing.
- HTTPS only.
- Never log auth headers, request bodies, token strings, signatures, or decoded claims.
- Generic failures; no diagnostic oracle revealing which token component failed.

## Failure behavior

Missing configuration, authentication failure, stale timestamp, replay, timeout, Mirror unavailable, token mismatch, or malformed response means cross-instance verification is false. Do not infer success from matching environment-variable presence, local round-trips, deployment status, or root health checks. Emergency Intelligence reachability remains a separate gate.

## Required tests before production configuration

1. Signature canonicalization and method/path/body tamper tests.
2. Invalid/missing signature and malformed-header tests.
3. Stale/future timestamp, duplicate nonce, and replay-cache tests.
4. Two independent processes or isolated app instances for token interoperability (not one-process monkeypatching).
5. Same session key accepts Primary token; different key rejects it.
6. Probe credentials cannot substitute for the visitor session signing key.
7. Captured response bodies and logs contain no token, payload, secret, signature, or authorization header.
8. Synthetic probe contains no visitor text or visitor-derived fields.
9. Timeout, unavailable Mirror, malformed response, and missing credentials all fail closed.
10. Route protection and exclusion from visitor UI are tested at the outer ASGI boundary.
11. Workflow order: Primary local readiness → authenticated Primary probe → Mirror verification; scheduled cadence remains Primary-only.

## Release gates

This document adds no endpoint, secret, environment variable, workflow call, or production behavior. First review the implementation PR and its exact route integration. Before production deployment, separately authorize the two new probe credentials and their placement. Configure them without printing values; deploy Primary-first; run the cross-instance check only after both versions are live.

**Acceptance criterion:** A workflow run proves a Primary-issued → Mirror-verified synthetic token exchange while only a boolean result is visible outside the application processes. Until that evidence exists, cross-instance Safety continuity remains unverified.
