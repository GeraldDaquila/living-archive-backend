## Provider transport provenance — source-seam continuation (2026-12-09)

This continuation is evidence-led and keeps production acceptance blocked.

### Current main
- `main` is `b0fb85a00658f29a776b54b8755e551e74d8de14` (2026-12-09 09:00:23Z).
- `provider_bank._http_json()` performs `urlopen()`, bounded body reads, UTF-8 decode and JSON parse, then returns the parsed object. The original response bytes/status/headers and a pre-request physical attempt identity are not carried forward.
- Candidate route creates `_provider_invocation_id` only in the successful result construction, after provider call, parse, normalization and validation. This is post-hoc correlation, not transport-origin attestation.
- `provider_gateway_service.execute()` returns parsed payload plus provider/model/preference order, but does not propagate attempt-scoped response evidence or selected transformation lineage.
- `specialist_adapters.invoke_specialist()` checks request_id and specialist_id contracts; these do not bind provider response bytes to final visitor content.

### Confirmed transport coverage
- OpenAI-compatible, Gemini, Mistral, NVIDIA, OpenRouter and Workers AI share Provider Bank HTTP JSON path(s), with provider-specific extraction after parse.
- Groq uses SDK `chat.completions.create()` and returns selected message content through `ProviderOutput`; it bypasses `_http_json()`. SDK-level content evidence must not be mislabeled as raw wire-body capture.
- Gemini vision fetches an approved image URL separately; it is a request-input asset, not model output evidence.
- OpenRouter invalid-shape retry is another physical request and must have a distinct attempt ID/evidence record.
- Provider call can also invoke a bounded same-model correction; correction output must have its own attempt and explicit accepted-output lineage.

### Architectural acceptance requirement
A single logical route may contain multiple physical transport attempts and one or more correction attempts. Evidence must be created before each physical call, bind response receipt to that attempt, distinguish complete raw wire bytes from SDK-exposed model content, then record extraction/normalization/parse/validation and selected candidate. Final visitor boundary must verify the selected accepted payload's digest and transformation lineage. Missing, incomplete, or mismatched evidence must reject certification (not weaken visitor service availability or falsely label deterministic recovery as provider success).

### Required implementation and tests
1. Add immutable attempt-scoped evidence types and redaction-safe endpoint identity; never persist auth headers, prompt, raw visitor text or provider body in logs.
2. Capture raw response bytes/status and response completion in actual HTTP transport before decode; test empty/truncated/body-read error, status/error path, altered bytes, and mismatched attempt.
3. Add honest SDK adapter evidence for Groq with a distinct evidence class; do not claim raw HTTP bytes when SDK only exposes parsed response objects.
4. Bind each adapter extraction to the matching transport receipt; ensure OpenRouter retry and Provider Bank correction each receive separate attempt IDs.
5. Propagate selected evidence through Provider Bank result, gateway result, specialist/handoff if used, composition and final visitor delivery. Preserve deterministic recovery as its own provenance class.
6. Test positive and tamper/mismatch rejection through actual adapter seams using controlled local fake HTTP/SDK responses; include gateway-to-finalizer visitor E2E and ensure no internal evidence/raw provider data leaks to visitor or logs.
7. Run exact-head focused tests and full suite; verify main/mirror source/config parity, and do separate authorized live visitor UI acceptance. No merge/deploy before all gates.

### Disposition
No implementation or tests are claimed in this audit-only branch. It is deliberately isolated from main and records the precise acceptance contract while the code patch is designed against all adapter paths. PR is draft and should remain unmerged until implementation and CI prove the contract.
