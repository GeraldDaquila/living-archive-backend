# Transport-origin attestation: runtime adapter coverage map

## Scope

Source-level map of every direct model-generation transport seam found in `provider_bank.py` on branch `diagnostic/transport-origin-provider-attestation-20261204`. This is an audit artifact, not runtime instrumentation. No test execution or live provider call is implied.

## Shared HTTP transport

The shared helper is `_http_json(url, headers, payload, provider, model, timeout=None)` (provider_bank.py around lines 996–1093). Its physical request boundary is the `urllib.request.urlopen(req, timeout=timeout)` call at line 1066. The current helper returns decoded JSON directly, so it has no transport attempt envelope available to its callers.

| Adapter / caller | Call site | Distinct evidence requirement |
|---|---:|---|
| Gemini generation | 1223 | Transport result must flow into candidate extraction (1224–1229); malformed/missing text is downstream invalid response, not transport failure. |
| OpenAI-compatible providers incl. OpenRouter, NVIDIA, Mistral, and gateway-compatible routes | 1329, 1331, 1333 | All three timeout branches need one common typed result contract. The nested `request(current_payload)` can issue multiple physical calls during recovery; each invocation must have its own ID. |
| Workers AI | 1530 | Transport result must flow into result extraction (1531–1540); empty text and diagnostic-shape checks remain downstream. |

## Separate SDK transport

Groq uses `_groq(...)` (around lines 1131–1161), with actual SDK invocation at `request_client.chat.completions.create(**kwargs)` (1153). When a timeout is supplied and `with_options` exists, the call explicitly sets `max_retries=0` (1143–1152); otherwise SDK retry policy may conceal multiple physical attempts. Do not count one adapter call as one physical transport attempt unless retry behavior is explicit and test-confirmed. SDK invocation and response parsing need separate evidence stages.

## Non-generation network operation

Gemini vision may fetch referenced images through a separate `urlopen` path before constructing generation payload parts (around lines 1180–1202). That is asset acquisition, not model-generation transport; it must not be mixed into the generation receipt. Its failure can prevent generation transport entry entirely.

## Integration decision

A helper-level observer or log is insufficient: capture currently consumes route receipt and provider-boundary records separately, while `_http_json` returns JSON only. The safe integration shape remains:

1. An explicit caller-owned attempt context is passed into each adapter invocation (never a process-global “last transport ID”).
2. The context records one ID at each actual HTTP/SDK entry, with terminal status bounded to disposition and HTTP status/category; no arbitrary exception text, prompt, output, headers, or full URL.
3. Adapter output carries explicit transport attempt references alongside parsed output, while preserving the existing public Provider Bank response contract for non-diagnostic callers.
4. Route success receipt remains distinct from transport entry and references the exact selected parsed output/attempt. Recovery attempts retain separate IDs and order.
5. Capture acceptance binds provider, model, operation, transport ID, successful terminal state, parsed-output digest, and route contract result; missing, duplicate, stale, or cross-request IDs fail closed.

## Mock-only test gates

- One ID per `urlopen` entry; no ID for preflight or request construction.
- HTTP 200 followed by body timeout; HTTPError; network timeout; malformed JSON; empty or malformed provider payload.
- OpenRouter first attempt fails and recovery attempt succeeds; assert distinct IDs and only selected output is bound.
- Gemini/Workers/OpenAI-compatible adapters preserve attempt metadata through extraction failure and successful extraction.
- Groq with timeout=0-retry and default retry behavior are modeled separately; no false one-ID claim for hidden retries.
- Concurrent adapter calls cannot exchange attempt IDs.
- Image asset fetch is excluded from generation receipt.
- Observer/collector failure cannot alter visitor behavior or leak request/response secrets.
- Capture verifier rejects route-only IDs, mismatched provider/model/operation, missing output digest, and duplicated attempt IDs.

## Status

Source audit only. This map does not implement the adapter propagation or capture-verifier migration, and does not certify full provider coverage. Tests remain unexecuted in this connected GitHub-only workflow. The PR stays draft/unmerged; live provider traffic, capture, registry/Gold Star writes, Render, and production remain untouched.
