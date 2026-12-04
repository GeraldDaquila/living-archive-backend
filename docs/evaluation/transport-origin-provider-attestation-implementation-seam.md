# Transport-origin attestation: implementation seam and exception map

## Source-confirmed seam

The current shared transport is `provider_bank._http_json(url, headers, payload, provider, model, timeout=None)`. It constructs a POST `Request`, computes a wall-clock deadline, and enters the provider request at:

```python
with urllib.request.urlopen(req, timeout=timeout) as response:
```

The helper then reads a bounded response body and parses JSON. HTTPError handling separately reads a bounded error body and raises `ProviderCallError(..., category="http_error")`; timeout and URL/network exceptions are translated to `ProviderCallError` categories. Exception messages currently may contain provider detail, so a diagnostic event must never serialize exception text.

## Correct instrumentation shape

A transport attempt scope belongs immediately around the actual `urlopen` call, not around the whole adapter or route. Create its opaque ID only after caller preflight and Request construction, immediately before the network call. The same ID must be retained in a local attempt context until one terminal transport disposition is finalized.

- Normal HTTP response: terminal `response_received` only after response headers are returned. Body-read timeout remains a later failure despite a response object.
- HTTPError: transport entry occurred and an HTTP error response exists; preserve bounded status only. Do not infer provider generation from the error-body read.
- Timeout/network exception before response: entry ID exists, terminal failure; no success receipt.
- JSON decode failure after HTTP response: transport stage remains response received, while parse stage separately fails.
- Empty/malformed provider payload or missing extracted text: transport may have returned HTTP success, but generation/contract stages fail.
- OpenRouter recovery invokes the nested request function a second time: each `_http_json` call needs its own ID; route receipt must group attempts without claiming the first attempt succeeded.
- Vision asset retrieval is a distinct image-fetch operation and must not be recorded as model generation.
- Groq SDK calls remain a separate seam; don't claim adapter-wide coverage from shared HTTP instrumentation.

## Propagation obstacle

The shared helper currently returns parsed JSON only. A telemetry-only ID emitted there cannot reach the adapter result, Provider Bank route envelope, or capture artifact. The capture harness reads the route-level `_provider_invocation_id` and provider-boundary events independently, so adding an observer event alone would leave the attestation gap intact.

A behavior-preserving integration needs an internal typed transport result or a scoped attempt ledger with explicit adapter propagation. Avoid changing the public return shape casually: multiple adapters and tests rely on parsed JSON, and route-success receipt semantics must remain distinct. Prefer an internal optional diagnostic context/result wrapper and adapt call sites explicitly, with contract tests for compatibility; don't use a global mutable “last ID” (concurrency/retry corruption risk).

## Fail-closed acceptance

Capture verifier must require:
- exact provider/model/operation;
- transport attempt ID minted at entry and unique in the capture;
- terminal transport result consistent with the chosen attempt;
- the chosen attempt explicitly associated with parsed provider output and route-success result;
- output digest matching the route/capture payload;
- no missing, duplicate, stale, cross-request, or route-only IDs.

Transport response, parsed JSON, non-empty generation, Provider Bank contract acceptance, and capture acceptance are separate booleans/stages. Never let observer failure alter provider behavior; never serialize prompts, answers, credentials, full URLs, query strings, headers, or arbitrary exception text.

## Next implementation gate

Before editing runtime code, map all `_http_json` callers and their response extraction/error handling, then add a minimal internal transport result and adapter propagation in the isolated branch. Instrument Groq separately with retries explicitly controlled or visible. Build mock-only tests across all active adapters and the capture harness. No provider calls, capture, deployment, production, registry writes, or quota/retry/timeout policy changes.
