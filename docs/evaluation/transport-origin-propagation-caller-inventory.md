# Transport-origin propagation: adapter caller inventory and compatibility decision

## Scope and source snapshot

Audited `provider_bank.py` on branch `diagnostic/transport-origin-provider-attestation-20261204`. This is a source inventory only; it does not establish runtime behavior through executed tests.

## Shared HTTP caller inventory

| Adapter / function | Shared transport use | Attempts per adapter call | Post-transport handling |
|---|---|---:|---|
| Gemini `_gemini` | `_http_json(url, {}, payload, "gemini", model, timeout=timeout)` | 1 generation attempt | Reads `candidates[0].content.parts[0].text`; wraps extracted text in `ProviderOutput`; malformed/missing shape becomes provider error |
| OpenAI-compatible `_openai_compatible` | Nested `request(current_payload)` calls `_http_json` with provider/model; timeout branches include explicit timeout, NVIDIA 12s, or default | 1 or 2; OpenRouter may call nested request again after invalid/non-JSON response | Parses `choices[0].message.content`, extracts supported text shapes; retry is a second physical HTTP attempt, not a continuation of the first |
| Workers AI `_workers` | `_http_json(url, Authorization header, payload, "workers_ai", model, timeout=timeout)` | 1 generation attempt | Extracts `result` text and fails closed on empty result |
| Groq `_groq` | SDK `request_client.chat.completions.create(**kwargs)`; not shared HTTP helper | SDK may retry unless explicit timeout path sets `max_retries=0` | Extracts choices/message content into normalized provider output; SDK boundary needs independent instrumentation |
| Gemini vision asset retrieval | Separate `urllib.request.urlopen` for image URL | Not model generation | Must be excluded from generation-origin proof |

Cloudflare gateway configuration and endpoint routing require a separate dispatch-level confirmation before describing adapter coverage as complete.

## Compatibility decision

The existing `_http_json` contract is parsed JSON. Replacing it globally with a typed result object would touch every adapter's response extraction and exception paths, and risks silently breaking private tests or callers that assume a dict. An event-only observer is insufficient because it cannot bind the transport ID to the exact response object consumed by the adapter.

The safest incremental candidate is an explicit optional per-call collector passed into `_http_json` (never a process-global “last ID”). It records a bounded attempt receipt into the caller-owned collector at the actual transport entry and terminal response/failure. The helper still returns parsed JSON unchanged. The OpenAI-compatible nested request owns a list and appends one receipt per physical call; only the attempt whose response was parsed/accepted can be linked to its output digest. Adapter return envelopes should carry these receipts in an internal diagnostic field, while public provider text and route-success `_provider_invocation_id` retain their existing meanings.

This design is not yet implemented. A collector alone is not end-to-end proof: route envelope and capture verifier must explicitly consume and validate the exact attempt ID, terminal state, provider/model, and response/output digest. No ID may be copied from an unrelated prior request, another retry, or a global slot.

## Failure-stage distinctions

- Preflight denial: no transport ID; no network entry.
- HTTP response headers received: transport response exists; generation/JSON/contract can still fail.
- Body read or JSON decode failure: retain transport identity and response stage separately from parse failure.
- HTTPError: bounded status only; never retain arbitrary error body or exception text in attestation.
- Network failure/timeout: ID exists only if actual transport entry occurred; no response/generation success claim.
- OpenRouter second request: new ID, distinct receipt.
- Groq SDK: separately instrumented physical attempts required; disabling retries changes behavior and is prohibited in this audit stage.

## Acceptance tests required before wiring

1. Mock `urlopen` verifies ID creation immediately before entry and no ID on preflight.
2. Parsed JSON return value remains byte-for-byte/type compatible with current helper contract.
3. Each OpenRouter recovery request yields a unique receipt; only the selected response binds to output digest.
4. Concurrent calls never cross-associate collector records.
5. HTTPError, timeout, body-read failure, malformed JSON, and empty provider text remain distinct stages with sanitized records.
6. Gemini/Workers/OpenAI-compatible/Groq adapter receipt propagation is covered independently.
7. Capture verifier rejects missing, duplicate, stale, wrong-provider/model, mismatched digest, route-only, and unlinked transport IDs.
8. Observer/collector errors never alter provider behavior or leak prompts, responses, secrets, full URLs, headers, or exception strings.

## Status

Inventory complete at source level. Runtime wiring, mock tests, CI, provider capture, and capture-verifier end-to-end validation remain outstanding. Production and live services remain untouched.
