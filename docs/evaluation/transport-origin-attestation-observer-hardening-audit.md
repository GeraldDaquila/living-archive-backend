# Observer-failure hardening audit — transport attestation seam

**Audited candidate commit:** `8dc321ab3d39befa1c14ee0f2e4516042379d8af`

## Verified source correction

The injected mock transport seam wraps collector writes in `record_best_effort()` for entry, pre-response timeout/network errors, invalid response metadata, out-of-range status, and valid/HTTP-error/unexpected response status paths. The underlying callable still runs when entry observation fails; its original return or exception is preserved. This is a local mock-seam behavior only, not real provider instrumentation.

## Boundary and remaining limitation

The helper receives a callable and only learns status after it returns `(response, status)`. Therefore it cannot observe a real HTTP response header separately from response-body completion, and cannot distinguish headers received then body-read timeout unless the injected transport itself exposes that phase. The current one-terminal prototype remains insufficient for the real `_http_json()` lifecycle.

A best-effort collector intentionally may miss evidence. Acceptance must fail closed when expected records are absent; provider execution must not be changed by diagnostic observer failure.

## Next safe step

Add a versioned phase-event contract and mock transport that explicitly exposes:
- transport entered;
- response headers/status observed;
- body complete or body-read failure;
- decode/JSON parse complete or failed;
- adapter extraction / Provider Bank acceptance.

Each stage is immutable and references the same attempt ID. Tests should interleave independent attempt contexts and prove a body timeout after 2xx headers cannot become an accepted generation. Then, and only then, design an adapter integration return envelope preserving the existing `_http_json()` public contract.

No live adapter, capture, production, Render, or registry changes are included.
