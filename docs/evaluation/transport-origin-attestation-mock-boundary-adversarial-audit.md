# Mock transport-origin attestation boundary — adversarial audit

**PR:** #2597  
**Reviewed exact head:** `65e223ad8db589e8c4526ad5ec7e150043c0a1b2`  
**Status:** candidate-only source audit; no runtime integration or production change.

## CI checkpoint

All six exact-head PR Actions workflows completed successfully. The historical full-suite diagnostic artifact was uploaded by workflow run [47453558431](https://github.com/GeraldDaquila/living-archive-backend/actions/runs/47453558431). This is repository test evidence only. Live Provider Bank smoke, matched-pair capture execution, and candidate-local execution were skipped by their respective workflows.

## Components reviewed

- `transport_stage_a_lifecycle.py` and `tests/test_transport_stage_a_lifecycle.py`
- `transport_mock_adapter_acceptance.py` and `tests/test_transport_mock_adapter_acceptance.py`
- `transport_mock_pipeline.py` and `tests/test_transport_mock_pipeline.py`
- `transport_adapter_byte_binding.py` and its tests
- `transport_selected_output_bytes_gate.py` and its tests
- Stage A wiring readiness and mock adapter acceptance design notes

## Positive findings

1. Stage A enforces per-attempt identity, ordered sequence, matching HTTP status, monotonic body byte progress, distinct body-complete/body-failed outcomes, and digest/length continuity across submitted body/decode/parse events.
2. The latest regression prevents non-2xx status from being represented as a successful body/decode/parse chain. HTTP error response evidence can remain recorded without promoting it to parse success.
3. Mock adapter binding hashes explicit response and extracted bytes and includes a declared transform identifier.
4. Selected-output byte validation recomputes evidence against the exact byte object supplied at the consumer boundary.
5. The injected mock pipeline mints a fresh invocation before each callback, uses bounded attempts, requires literal `True` acceptance, selects one accepted final attempt, and keeps prior attempt summaries payload-free.
6. The candidate documents consistently state that caller-built event chains and injected callbacks do not authenticate physical provider transport origin.

## Residual trust and semantic gaps

### A. The mock producer and verifier share the same caller-controlled boundary

The mock harness receives response bytes, extracted bytes, event data, and callbacks from its own caller. A malicious or incorrect caller can construct a coherent story around fabricated bytes. The digests detect accidental byte changes between supplied objects; they do not prove a live provider supplied the response.

**Disposition:** accepted as a limitation of mock contract tests, not a defect that can be repaired by adding more self-generated attestations.

### B. Acceptance callback is only modeled as a boolean

The mock pipeline passes exact extracted bytes to `accept` and requires literal `True`. This proves which object was passed to the test callback and that the callback reported success. It does not prove that a real Provider Bank consumer persisted, validated, or used those exact bytes, nor that its acceptance event is independently owned.

**Next mock gate:** model a consumer-owned acceptance receipt minted only after the consumer independently hashes its actual input bytes; bind receipt ID, selected attempt ID, adapter transform identity, and digest/length. Add negative tests for forged receipt, consumer hashing a different object, altered selection, duplicate acceptance, and receipt generated before validation. Explicitly label this as mock consumer ownership, not physical-origin authentication.

### C. Stage A digest fields are consistency assertions, not independently recomputed evidence

The lifecycle collector validates equality of submitted digest and length fields between milestones. It does not hold body bytes and recompute SHA-256 at each phase. Thus a caller can submit a self-consistent but false digest chain.

**Next mock gate:** add a separate byte-owning test harness that derives body digest/length from bytes held at the simulated body boundary, then emits events from that controlled boundary. Keep the public event collector as a consistency validator and retain the caller-forgery demonstration.

### D. The mock retry wrapper deliberately changes callback exception semantics

`run_injected_mock_pipeline` catches callback exceptions, records a type-only terminal, and retries. This is useful harness behavior but cannot be copied around production adapters without altering propagation, retry policy, timeouts, and provider behavior.

**Disposition:** keep mock-only. Any adapter integration must preserve original return/exception and retry semantics under separately authorized design and tests.

### E. The successful mock adapter harness synthesizes its own lifecycle

`run_mock_adapter_acceptance` constructs entry/response/body/decode/parse events from caller-supplied mock bytes and then performs extraction and acceptance. This is a deterministic acceptance-contract fixture, not evidence that transport phases were observed independently.

**Disposition:** retain its explicit mock labeling. Do not join its synthetic events to real provider receipts or call it a runtime adapter integration.

## Decision

The candidate is adequately bounded for mock/contract testing, but it has not crossed into independently owned transport or consumer evidence. No real adapter wiring is justified by these mock passes alone.

Continue with a small, isolated mock consumer-owned receipt experiment and exact-byte Stage A event-source harness. Do not modify `provider_bank.py`, adapters, routing, retry/quota/timeout behavior, capture, production branches, Render, credentials, or live provider traffic. Keep PR #2597 draft and unmerged.


## Mock consumer-owned receipt experiment — 2026-12-05

Added `transport_mock_consumer_receipt.py` and `tests/test_transport_mock_consumer_receipt.py` on this PR branch. The mock consumer hashes the exact input bytes it receives and emits a payload-free receipt binding invocation, normalized provider/model, declared transform, byte length, and SHA-256. A separate validator recomputes the digest from the supplied consumer input and rejects changed bytes, identity/transform cross-binding, altered digest, or altered length. Tests also check non-byte input and receipt payload omission.

This narrows the earlier mock gap by putting digest computation inside a distinct consumer object rather than relying only on producer-supplied evidence. It remains caller-controlled Python test infrastructure: public dataclasses can be forged, receipt IDs are local sequential labels, the consumer object is not Provider Bank, and there is no authenticated transport source. Do not describe this as independent runtime attestation.

**Next gate:** run the new targeted tests and all exact-head PR workflows; inspect their artifact/test summary; then adversarially test duplicate/stale receipt selection and consumer failure before receipt minting. Keep real adapter instrumentation and live capture separately unauthorized.


## Mock receipt issuer-membership adversarial gate — 2026-12-05

Extended the mock consumer with validate_issued_receipt, which requires the exact receipt object to be present in that consumer instance's in-memory issuance list before checking identity and recomputed byte digest. Added negative tests for a changed receipt ID, a receipt from a different consumer instance, and validation before minting by the receiving consumer. This closes a narrow mock harness hole where the standalone verifier accepted any caller-constructed receipt with a non-empty ID.

This is deliberately only an in-process object-identity/issuance simulation. It is ephemeral, forgeable through Python/runtime control, and does not establish authenticated durable receipt storage, independent Provider Bank acceptance, or transport origin. The generic verifier remains useful for checking receipt fields; consumer membership must be checked when testing issuance lifecycle.

Commits: b4df7213f9ac9fa8572c86f6bdf8ac279cac473d (issuer membership method), f7568b132d605366a5f63cbe5e5b3f9ad4c6b6e9 (adversarial tests). Exact-head CI status is pending; do not claim these tests passed until the workflow completes.


## Receipt-suite CI and replay guard checkpoint — 2026-12-05

The exact commit `562619d1bc2dc33c9bef8f9b034e1497321c34d9` ran [Transport-origin attestation prototype tests #260](https://github.com/GeraldDaquila/living-archive-backend/actions/runs/47455253471) successfully. The deterministic job passed all listed suites, including the newly added mock consumer receipt suite. That workflow validated the pre-replay-guard receipt version.

Follow-on commits `dac772a86e4a3fe9af11d08b634e73539c0b7f53` and `c9ae6b0fd6264d488f2ffa2fa5ca0549a657a5a6` add a mock-only one-shot validation set and a replay rejection test. Exact-head CI for the replay-guard version is pending. The one-shot set is in-memory and per consumer instance; it does not provide distributed replay protection or durable/authenticated acceptance.


## Replay-guard exact-head CI and duplicate mint gate — 2026-12-05

The replay-guard test version at commit `c9ae6b0fd6264d488f2ffa2fa5ca0549a657a5a6` completed [prototype workflow #264](https://github.com/GeraldDaquila/living-archive-backend/actions/runs/47455340127) successfully. All 15 listed deterministic test steps passed, including receipt tests and computed output-byte evidence.

Follow-up commits `5c341d8037a6602131d6d8ddaefc947763629ea7` and `fb4dcf69db9cf13dc1c5d672114709dc216dca98` prevent and test duplicate receipt minting for the same invocation/provider/model/transform tuple. This is a narrow mock lifecycle invariant; exact-head CI for this follow-up is pending. Different invocation IDs remain the intended representation for separate attempts.
