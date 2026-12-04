# Transport-origin Provider Bank attestation: adapter matrix and test protocol

This companion protocol operationalizes the acceptance plan in `transport-origin-provider-attestation-plan.md`. It is still documentation-only; implementation and capture remain gated.

## Adapter coverage matrix

| Adapter path | Transport mechanism | Instrumentation boundary | Coverage condition |
|---|---|---|---|
| Gemini | shared `_http_json` | Immediately before `urllib.request.urlopen` | Entry and terminal disposition use same ID |
| Workers AI | shared `_http_json` | Immediately before `urllib.request.urlopen` | Entry and terminal disposition use same ID |
| OpenAI-compatible providers | shared `_http_json` | Immediately before `urllib.request.urlopen` | Entry and terminal disposition use same ID |
| Groq | SDK `chat.completions.create` | Immediately before SDK request call | SDK attempt ID is propagated to result |
| OpenRouter recovery retry | shared `_http_json`, second attempt | Mint a distinct ID for each transport attempt | Route-level invocation links all attempts, but never conflates IDs |

Do not infer provider coverage from helper coverage alone. Adapter inventory must be derived from the active dispatch table and verified against the concrete call sites.

## Event contract

Each record must be a bounded JSON object with a schema version and event type. Required fields:

- `schema_version`: fixed integer
- `event_type`: one of `transport_entered`, `transport_response_received`, `transport_error`
- `invocation_id`: random opaque ID, generated at transport entry
- `provider`, `model`, `operation`: bounded identifiers
- `attempt_index`: bounded positive integer within one route attempt
- `elapsed_ms`: terminal event only, nonnegative and bounded

Forbidden fields include prompt/message content, provider response text, API keys, authorization headers, full URLs, URL query strings, arbitrary exception strings, and user-identifying data.

## State distinctions

```
quota / credential / config preflight
    ├── denied -> no invocation ID, no transport-entered event
    └── admitted -> transport invocation ID minted
          ├── transport error / timeout -> ID exists, no successful transport receipt
          └── response received -> transport receipt exists
                ├── malformed / empty response -> not a successful generation
                └── parse and contract validation succeed -> candidate generation
                      └── route envelope and capture receipt bind same ID
```

The terminal transport event is not itself proof of a valid provider answer. Contract validation and route-level success are separate stages and must retain separate evidence.

## Deterministic test protocol

Use adapter spies, local fake response objects, and monkeypatched SDK clients. Tests must not call external provider endpoints.

1. **ID lifecycle:** ID absent before preflight; present only when transport begins; stable through adapter result and route envelope.
2. **No transport on denial:** quota denial and missing credential produce no entry event and no invocation ID.
3. **Terminal exclusivity:** one transport entry maps to one terminal disposition; duplicate terminal events fail validation.
4. **Failure safety:** HTTP error, SDK exception, timeout, invalid JSON, empty content, and contract rejection never set successful execution attestation.
5. **Retry distinction:** each physical transport attempt has a distinct ID; route attempt grouping is explicit and cannot make a failed attempt appear successful.
6. **Cross-operation rejection:** operation/provider/model mismatch between event and receipt is rejected.
7. **Missing/forged receipt rejection:** route-only ID, absent transport entry, duplicate ID, or mismatched digest is rejected.
8. **Concurrency isolation:** parallel adapter calls cannot exchange IDs or receipts.
9. **Observer resilience:** diagnostic sink failure does not alter answer, routing, retry count, quota settlement, or transport result.
10. **Privacy:** serialized events contain no prompt, answer, secret, complete endpoint, or arbitrary exception detail.
11. **Restoration:** test harness restores original diagnostic sinks and monkeypatches on both pass and exception.
12. **Adapter completeness:** each active adapter in the dispatch inventory has at least one entry/terminal pair test; newly added adapters fail a coverage guard until registered.

## Capture readiness gate

Capture remains disabled until:

- adapter inventory is complete;
- all deterministic tests pass;
- event/receipt correlation is verified from the producer to the capture artifact;
- the verifier rejects route-only attestations;
- CI clearly separates contract tests from actual provider capture;
- a human-reviewed, explicitly authorized capture run is planned separately.

## Safety boundary

This protocol does not authorize live provider calls, candidate activation, registry writes, production promotion, or deployment. PR #2593 remains open and unmerged.
