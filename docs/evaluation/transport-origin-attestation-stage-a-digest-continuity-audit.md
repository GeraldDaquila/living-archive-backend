# Stage A digest continuity and trust-boundary audit — 2026-12-05

## Scope

Source review of `transport_stage_a_lifecycle.py` and `tests/test_transport_stage_a_lifecycle.py` at candidate head `7701419c77c47c9ddba86010cb9d2e11bb2fc24a`. This is a code/test audit only; no runtime instrumentation or provider/capture execution.

## Digest and byte-length continuity now present

The collector explicitly compares:

- `DECODE_COMPLETE` and `DECODE_FAILED` digest and byte length against the preceding `BODY_COMPLETE` event for the same invocation.
- `PARSE_COMPLETE` and `PARSE_FAILED` digest and byte length against the preceding `DECODE_COMPLETE` event for the same invocation.

The regression suite covers altered digest and altered length on both success and failure transitions, and asserts rejected records leave the collector snapshot unchanged. Per-invocation event lookup and state prevent mixing those phases across interleaved attempts.

Therefore the older concern that downstream decode/parse records were not checked against prior input evidence is resolved in the current candidate code. No duplicate patch is warranted.

## Remaining limitations / next evidence gap

These comparisons establish consistency between caller-submitted records, not a digest computed from actual network bytes or proof of physical transport origin. The schema accepts arbitrary non-empty digest strings (including fixture labels such as `sha256:full-body`) and does not independently recompute a cryptographic hash from retained body bytes. It also does not prove the parser consumed those exact bytes or bind a parsed object to a canonical serialization/output digest.

The collector's public dataclasses and methods remain caller-constructible. A self-consistent fabricated entry→headers→body→decode→parse chain is accepted by design, as a regression test demonstrates. This is a mock lifecycle consistency validator, not an origin authenticator.

## Decision

No Stage A continuity defect was found in the currently implemented comparisons. Remaining work is a separately scoped evidence contract: retain or pass the actual body bytes to a controlled consumer, recompute SHA-256 and length there, and bind decode/parse/adapter output to that consumer-owned receipt. Real adapter integration would additionally require trusted caller-owned transport-entry instrumentation and must remain separately authorized and reviewed.

## Safety and verification boundary

- Diagnostic candidate branch only; PR #2597 remains draft/open/unmerged.
- No provider adapter/Provider Bank wiring, live traffic, capture execution, Render, production branch, credentials, registry/Gold Star mutation, deployment, or activation.
- This note is a source audit, not a new test result.
- The green workflow at `47458123224` validates deterministic candidate suites only; it does not establish physical transport authenticity, real Provider Bank consumption, durable capture lineage, or release readiness.
