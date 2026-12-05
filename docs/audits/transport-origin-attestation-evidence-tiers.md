# Transport-origin attestation: evidence tiers and acceptance boundary

Status: candidate-only design audit for PR #2597. The prototype is not wired to
Provider Bank or a live provider adapter.

## What the current collectors establish

| Layer | Current checks | What it does not establish |
| --- | --- | --- |
| `TransportAttemptCollector` | A caller-recorded entry, provider/model consistency, and one terminal disposition per ID | Ordered response/body/decode/parse phases, byte lineage, authentic transport entry |
| `TransportPhaseCollector` | Declared entry → 2xx response → body complete → decode complete → parse terminal sequencing; matching ID/provider/model/token and HTTP status | That token or events came from a physical network call; response bytes, decode input, or parser input; output digest; provider acceptance |
| Mockable transport seam | Runs injected callable, records bounded status/exception classes, preserves result or original exception | Real adapter behavior, durable event capture, provider response body, canonical extraction |
| Downstream output/acceptance contract | Must independently bind exact bytes, digest, invocation and authenticated acceptance evidence | These properties are not supplied merely by a closed lifecycle ledger |

## Acceptance implications

A closed attempt or phase ledger is useful as a local lifecycle consistency signal,
but it must not be promoted to transport-origin proof or accepted-output provenance
without separate evidence. A stronger future contract should correlate immutable
byte capture (length and digest recomputed from captured bytes), decode/parse input
identity, the selected attempt and complete retry history, and a verifiable
Provider Bank acceptance receipt. Any absent, incomplete, caller-forgeable, or
uncorrelated record should fail closed at the downstream acceptance boundary.

## Scope and safety

This document describes deterministic local tests and their trust boundaries only.
It does not claim provider/runtime integration, live traffic capture, durable
receipt issuance, production readiness, or successful Provider Bank acceptance.
