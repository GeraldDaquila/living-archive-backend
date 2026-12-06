# FSD Steward Identity and Entitlement — Architecture Decision Proposal

Status: proposal for review; no auth or runtime implementation authorized.
Related: #1028 (FSD production integration absent), #2639 (diagnostic inquiry boundary).

## Decision to make

A password-protected WordPress page is not proof of steward identity or entitlement. Before any FSD analysis/navigation API is exposed, the system must identify the requesting steward server-side and verify that the account is entitled to use the diagnostic.

This document proposes a least-change, site-native authorization path for review. It does not claim that the required account/role/entitlement system currently exists.

## Current verified constraints from #1028

- The published FSD app is a client-side fixed-scoring questionnaire, not an AI diagnostic.
- The active Stewardship Access Gateway customizes password-protected page forms; it does not implement authentication.
- The dormant Woody FSD bridge is administrator-only, inactive, and not suitable for steward access.
- Production backend has no FSD route; WordPress and Render probes previously returned 404.
- Therefore there is no current steward authorization contract to reuse as-is.

## Proposed architecture (preferred for evaluation)

Use WordPress as the steward identity and entitlement authority, with a server-side proxy boundary:

1. Steward signs in through the existing WordPress account system (or a separately approved identity provider integrated with WordPress).
2. A server-side WordPress entitlement check determines whether that account is allowed to invoke FSD. A page password, client-supplied username, hidden field, or JavaScript flag is never sufficient.
3. The browser calls a narrowly scoped WordPress REST endpoint using the authenticated WordPress session and REST nonce. The nonce protects against CSRF; it is not itself the entitlement check.
4. The WordPress endpoint validates account identity, entitlement, request schema, size limits, rate limits, and session state before forwarding.
5. WordPress forwards to the backend over HTTPS using a server-held service credential or a short-lived signed assertion. The credential must never be delivered to browser code.
6. Backend validates the trusted proxy assertion, audience, expiry, scope, and replay controls before processing. Reject direct anonymous requests and invalid/expired assertions.
7. Backend returns a typed, bounded response. WordPress safely relays it; frontend renders only defined fields. Errors do not disclose provider bodies, exception traces, secrets, or internal reasoning.
8. Log only privacy-minimized operational metadata (decision/status, request correlation, bounded reason codes). Do not retain visitor narrative or provider response bodies by default.

## Alternatives and tradeoffs

### A. WordPress authenticated session + server-side entitlement + WP proxy (preferred to investigate)
Pros: identity/authorization stays at the existing site boundary; browser never receives backend credential; supports revocation and access tiers.
Prerequisites: confirm WordPress account enrollment, steward entitlement source, session behavior, nonce handling, and secure server-to-server credential storage.

### B. Dedicated identity provider with backend token validation
Pros: clear identity lifecycle, portable access, strong token claims.
Costs: introduces identity-provider setup, integration and operational burden; requires a decision on user enrollment and entitlement source.

### C. Shared page password or client-side access flag
Rejected. It does not establish individual identity, entitlement, revocation, or trustworthy server-side authorization.

### D. Administrator-only bridge
Rejected for steward-facing product use. Admin capability is not the steward entitlement model and must not be activated as a shortcut.

## Required owner decisions before implementation

- What is the canonical steward account source: existing WordPress users, external identity provider, or another governed registry?
- Who grants/revokes FSD entitlement, and what is the server-verifiable representation (capability, role, membership record, or signed entitlement)?
- Is access individual, cohort-based, subscription-based, or otherwise limited?
- What is the retention policy for request metadata and any visitor-provided diagnostic material?
- Is WordPress proxy the approved trust boundary, and where is the backend service credential managed/rotated?

Do not guess these governance decisions or silently create a broad access rule.

## Security acceptance checklist

- Unauthenticated browser, logged-in non-entitled user, expired session, invalid nonce, and revoked steward all fail closed.
- Entitled user succeeds only through the approved WordPress boundary.
- Direct public backend requests fail closed; valid proxy assertions are scoped, expiring, audience-bound, and protected against replay as appropriate.
- Rate/size limits and safe error contracts are enforced server-side.
- No provider raw body, secrets, exception details, internal reasoning labels, or visitor narrative appear in logs or unauthorized responses.
- Entitlement revocation takes effect within a defined bounded interval.
- Tests cover identity/entitlement failure, session renewal, proxy failure, backend failover, and normal-query non-interference.
- Actual logged-in steward page → WordPress endpoint → backend → response rendering E2E is verified before release.

## Release guard

This is an architecture proposal, not a decision or implementation. FSD remains NOT AI-INTEGRATED under #1028. No endpoint, role, entitlement, proxy, secret, bridge, public page destination, or production service is changed by this document. Implementation requires the missing identity/entitlement owner decisions and existing release gates.
