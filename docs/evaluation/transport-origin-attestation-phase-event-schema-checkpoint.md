# Phase-event schema checkpoint — transport-origin attestation

**Candidate commits:** `ae6c867a69af8e1557405b291e93087b8813aa26`, `2ef14450367d4dae01d65102671a68b084030882`, `726cde21675714f86c974af7016556c275d4a594`.

## Added schema vocabulary

The immutable event disposition enum now distinguishes `BODY_COMPLETE` / `BODY_READ_ERROR`, `DECODE_COMPLETE` / `DECODE_ERROR`, and `PARSE_COMPLETE` / `PARSE_ERROR` from the earlier transport response event. Post-response events require a known successful HTTP status and explicit response-received evidence.

New tests exercise the metadata validation of these phase event records and reject missing response/status or non-2xx status.

## Scope and limitation

This is schema vocabulary and record validation only. The collector still enforces one terminal record per invocation and has not been upgraded to a multi-phase sequence validator; the helper still receives status only after the injected callable returns. No real provider transport, body-read event emission, parse event emission, adapter propagation, or capture binding is implemented. This work must not be described as end-to-end attestation.

The source and tests were updated through GitHub; no local test runner is available in this connected workflow. Exact-head Actions status must be checked separately.
