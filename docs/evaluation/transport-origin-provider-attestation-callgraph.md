# Provider Bank transport-origin integration call graph

## Review status

Source-level adapter inventory completed against the diagnostic branch. This is a design/audit artifact only: no runtime adapter changes, no provider calls, no capture, no live service/deployment changes.

## Confirmed call graph

- `_http_json(url, headers, payload, provider, model, timeout)` is the common generation HTTP transport. It creates a `urllib.request.Request`, then enters the network at `urllib.request.urlopen(req, timeout=timeout)`. It parses JSON only after reading the bounded response body.
- Gemini generation adapter `_gemini(...)` sends generation through `_http_json(..., "gemini", model, ...)`. Before that, Gemini vision mode may separately fetch approved Living Archive image assets using `urllib.request.urlopen(request, timeout=8)`. That asset fetch is not a model-generation attempt and must not be mislabeled as provider invocation.
- OpenAI-compatible adapter `_openai_compatible(...)` routes OpenRouter, Mistral, NVIDIA and other configured OpenAI-style endpoints through `_http_json`. Its nested `request(current_payload)` can be called twice for OpenRouter's one permitted recovery after an invalid/non-JSON response. Each call is a distinct actual HTTP attempt and needs its own ID; one adapter-level ID would incorrectly collapse retry attempts.
- Workers AI adapter `_workers(...)` calls `_http_json(..., "workers_ai", model, ...)`. Cloudflare gateway configured endpoints also appear in provider inventory; dispatch/callsite must be checked before declaring their coverage.
- Groq adapter `_groq(...)` uses `request_client.chat.completions.create(**kwargs)` directly through the SDK. It is outside `_http_json`. When `timeout` is passed, `with_options(timeout=..., max_retries=0)` deliberately suppresses SDK retries; without timeout the SDK's default retry policy may cause multiple underlying transport attempts that are not visible to this wrapper.
- The successful Provider Bank route envelope currently assigns `_provider_invocation_id = uuid.uuid4().hex` only after parsing/normalization and contract checks have succeeded. That value is a route success receipt, not evidence minted at transport entry.
- Candidate observer/trace hooks around the route record attempt/outcome events, but source review did not find a per-transport attempt ID bound from adapter network entry through terminal transport disposition, parsed generation, and route/capture receipt.

## Integration implications

1. Instrument the shared `_http_json` exactly around the actual `urlopen(req, timeout=timeout)` entry, after request construction and all caller preflight. Use a per-call attempt scope so every OpenRouter retry gets a separate ID.
2. Record one terminal result for each ID, with outcome categories response received, HTTP error, timeout, or network error. Do not include raw URL, query string (Gemini embeds API key in URL), request/response bodies, headers, credential data, or provider exception strings.
3. Distinguish transport response from JSON decode, adapter extraction/non-empty text, and Provider Bank contract acceptance. An HTTP 200 empty or malformed response must have a transport receipt but fail generation/contract stages.
4. Instrument Groq separately at SDK call boundary. Its retry behavior must be explicit: either force a single SDK attempt for diagnostic scope or instrument each underlying retry. A single ID cannot truthfully attest hidden SDK retries.
5. Cloudflare gateway must be traced to its exact adapter and included in coverage only after confirming it reaches a transport hook.
6. Keep route-level `_provider_invocation_id` semantics unchanged until capture consumer migration is designed. Then rename/reclassify route-success identity or carry a separate transport attempt ID; never silently claim the old field is transport-origin.
7. Bind capture evidence to provider/model/operation, attempt ID, adapter terminal disposition, parsed output digest, and route contract result. Reject missing/mismatched IDs and transport-only success.
8. Test concurrency, retry attempt separation, observer exceptions, dropped/duplicate terminal records, preflight denials, malformed response/empty content, and route contract rejection using mocks only.

## Safety and release gates

- This audit does not modify `provider_bank.py`, `main.py`, Render, provider credentials, runtime quotas, timeout/retry policies, Gold Star activation, or registry records.
- No actual provider capture or live-provider request.
- PR #2597 remains draft and unmerged until the end-to-end producer-to-capture chain is implemented and deterministic tests plus repository CI actually run.
