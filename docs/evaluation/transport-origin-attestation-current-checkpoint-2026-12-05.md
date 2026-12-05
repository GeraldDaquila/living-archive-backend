# Transport-origin attestation current checkpoint — 2026-12-05

## Current candidate state

Repository: `GeraldDaquila/living-archive-backend`
PR: [#2597 — Define transport-origin Provider Bank attestation requirements](https://github.com/GeraldDaquila/living-archive-backend/pull/2597)
Branch: `diagnostic/transport-origin-provider-attestation-20261204`
Head at checkpoint: `da6b01ed78a950bf3bac1596b8c8e1c7d42e0b15`

PR remains draft, open, and unmerged. PR #2593 and production branches remain untouched.

## Exact-head workflow status

Completed green at the current head:

- Transport-origin attestation prototype tests — run `47458657938`, all 17 deterministic steps passed.
- Gold Star candidate-local matched-pair evaluation — run `47458658048`, contract/evaluation workflow passed; local execution remains skipped.
- Objective-integrity Gold Star matched-pair Provider Bank pilot — run `47458657910`, contract/harness passed; capture execution remains skipped.

Still in progress at last check:

- GitHub QA Consolidation — run `47458657962` (safety regression and registry/static QA jobs still executing).
- v487 production validation — run `47458657941`.
- Historical test failure inventory — run `47458657920`.

These broader workflow labels do not imply this PR is production-ready. Report each run's final conclusion separately when it settles.

## Audits completed

1. Cross-module accepted-output audit: composite mock acceptance now composes adapter exact-byte gate and consumer-issued receipt.
2. Stage A digest continuity: decode digest/length binds to body complete; parse digest/length binds to decode complete. Tampered values are rejected atomically.
3. Consumer receipt trust seam: exact bytes are hashed by the mock consumer and bound to invocation/provider/model/transform; issuer membership and one-shot replay checks are in-process only.
4. Capture-consumer readiness: existing capture contract already states the missing route/capture binding and fail-closed requirements; no runtime capture verifier consumes the mock receipt.

## Evidence boundary

Green deterministic tests demonstrate internal mock contract consistency only. They do not prove physical HTTP/SDK entry, trusted origin of response bytes, actual Provider Bank consumption/storage, canonical extraction from live parsed response, durable receipt issuer state, route selection linkage, or capture acceptance.

Existing contract's required future binding includes request/operation, provider/model/adapter, physical attempt ID, successful transport disposition, parsed/extracted output digest and contract status, route-selected output digest, and capture acceptance. It requires rejection of missing, duplicate, stale, cross-request, mismatched, unselected, failed-transport, and digest-inconsistent evidence.

## Decision / next work

No further mock consistency patch is justified by the reviewed code; existing tests and contract documents cover these checks. The next work should remain audit/specification and final workflow reconciliation unless a concrete candidate-only defect is found. Any actual adapter instrumentation, Provider Bank runtime binding, route receipt migration, or capture verifier change requires a separate explicit scope and authorization.

## Safety

No provider/runtime wiring, live traffic, capture execution, Render, production branch changes, credentials, registry/Gold Star mutation, deployment, or activation. No claim of release readiness.


## Follow-on lifecycle characterizations (2026-12-05)

Candidate head advanced through:
- `923a897921e9c345057617ac4d22fe8ff0d3e45b`: a caller-created provenance token can be reused across two complete invocation histories; token correlation is not uniqueness or authenticity proof.
- `053c070a8b4b90d923105f96b268dd6d131a364c`: terminal TIMEOUT and HTTP_ERROR close an attempt in the phase collector; closure is not parse success or Provider Bank acceptance.
- `725e923e56564679f330ee6d2cb52812d7c8e4bb`: HTTP 429 closes directly as ENTERED→HTTP_ERROR, with no body/decode/parse phases. Consumers must inspect terminal disposition separately.

At `725e923e56564679f330ee6d2cb52812d7c8e4bb`, prototype tests and both candidate-local/Provider Bank pilot contract workflows completed successfully. QA Consolidation, v487 validation, and historical failure inventory remained in progress. Exact-head completion is not established for those workflows.

The latest source review did not establish a new phase-ordering defect. Existing gaps remain: records and provenance tokens are caller-constructible; the collector validates declared lifecycle consistency rather than authentic physical transport origin; phase events do not bind response/body bytes or prove canonical parse/extraction; closure and digest declarations do not establish actual Provider Bank acceptance. Continue candidate-only evidence work; no runtime wiring or production activation.
