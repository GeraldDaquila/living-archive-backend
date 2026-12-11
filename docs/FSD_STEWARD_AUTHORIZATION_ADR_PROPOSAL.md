# FSD Access Architecture — Correction to Prior Authorization Proposal

Status: corrective design note; no runtime or production change authorized.
Related: #1028 (FSD production integration absent), #2639 (diagnostic inquiry boundary), PR #2641 (prior proposal).

## Correction

The prior draft incorrectly inferred that FSD must require a new individual steward identity and entitlement system because the existing Stewardship Access mechanism is key-based rather than account-based. That was an architectural overreach and is withdrawn as a requirement.

The public Living Archive and the protected Stewardship Archive are distinct access domains. The established Stewardship Access threshold governs entry to the protected archive, including T4 Codices and deeper formation resources. Its one-time exchange and Stewardship Access Key should not be replaced or duplicated by a new FSD-specific membership/login layer without an actual product requirement.

FSD is a distinct diagnostic journey and is not automatically behind the Stewardship Access paywall. Its availability and access policy must be determined from its actual product placement and owner intent, not assumed from the existence of the protected archive.

## Preserve existing architecture

- Preserve the current public/protected distinction and Stewardship Access threshold.
- Do not create a duplicate steward subscription, account, login, entitlement registry, or access branch solely to enable FSD.
- Do not make FSD paid or protected by implication.
- Do not alter the existing Stewardship Access Key mechanism or T4 archive protections as part of FSD integration.
- Do not activate the dormant administrator-only FSD bridge or expose a public backend endpoint without a proper security contract.
- Keep FSD's AI integration, request validation, rate limiting, safe errors, privacy, and backend trust boundary as engineering requirements independent of a new paywall decision.

## Correct next decision

First establish the intended FSD visitor journey and access policy from the existing public site architecture:
1. Is FSD a public diagnostic tool, an existing protected resource, or an optional tool with its own clearly defined boundary?
2. What existing access control, if any, already applies to its actual WordPress page?
3. What is the minimal server-side security contract needed to safely connect its visitor interface to the backend, without inventing a separate paid steward identity system?

Only if a concrete requirement proves that existing controls cannot safely support FSD should a new identity/entitlement mechanism be proposed—and then it must be scoped to that demonstrated need, not duplicated as a parallel Stewardship Access architecture.

## Release guard

FSD remains NOT AI-INTEGRATED under #1028. This document corrects the prior proposal; it does not authorize API implementation, endpoint exposure, bridge activation, paywall changes, public-page repointing, or production deployment. The inquiry boundary in #2639 remains a separate diagnostic-quality concern.
