# Injected mock transport-to-acceptance pipeline

This checkpoint adds a deterministic, network-free orchestration harness for the
future adapter integration boundary. It accepts explicit transport, extraction,
and acceptance callbacks and passes the exact extracted `bytes` object to the
acceptance callback.

## Tested contract

- Each injected transport attempt receives a fresh opaque invocation ID before
  the transport callback is called.
- Retry attempts have distinct IDs; the first literal-True acceptance is selected.
- Response and extraction boundaries require explicit immutable bytes.
- Acceptance receives the adapter's extracted bytes without re-encoding.
- Only literal `True` means accepted; truthy substitutes fail closed.
- Exceptions are represented only by their type in the attempt outcome; exception
  text is not retained in the diagnostic record.
- Attempts are bounded (1–8); exhaustion raises a generic failure.

## Limits

The callbacks and response bytes are controlled by the test harness. This is
mock pipeline integration, not evidence of physical provider transport origin,
actual adapter instrumentation, Provider Bank runtime acceptance, or capture
acceptance. No `provider_bank.py`, provider adapter, live network, credential,
production route, or runtime behavior was changed. This must not be promoted as
a runtime attestation or capture-readiness proof.
