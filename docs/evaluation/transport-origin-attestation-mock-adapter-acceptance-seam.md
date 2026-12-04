# Mock adapter-to-acceptance integration seam

Added `transport_mock_adapter_acceptance.py`, a deterministic, network-free candidate harness modeling the evidence sequence: transport lifecycle → explicit adapter output bytes → digest evidence → selected output acceptance against the exact bytes Provider Bank receives.

Four tests cover matching bytes, changed bytes rejected, explicitly declared adapter transformation bound to the same downstream bytes, and rejection of ambiguous text input.

## Trust and integration boundary

This is mock-only. The harness itself controls its event and byte inputs; it does not prove physical provider response provenance or runtime Provider Bank integration. A real adapter must identify its canonical extraction byte contract, and the actual acceptance consumer must invoke the strict gate on the exact bytes it consumes. No `provider_bank.py` or provider call sites were modified. No network, credentials, production routing, Render, capture, or live traffic involved.
