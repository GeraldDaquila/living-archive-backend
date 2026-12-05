# Transport output acceptance contract — candidate checkpoint

This checkpoint adds an isolated fail-closed contract after transport parsing. It does not wire Provider Bank, adapters, capture, or live traffic.

## Required evidence sequence

For one selected invocation ID, the prototype contract requires the exact successful event order:

1. transport entry
2. successful response headers/status
3. complete response body
4. decode complete
5. JSON parse complete
6. adapter output extraction complete
7. Provider Bank acceptance of that extracted output

The acceptance record binds invocation ID, normalized provider, model, a lowercase SHA-256 output digest, adapter extraction completion, and Provider Bank acceptance. Any missing/mismatched stage fails closed. A timeout, failed body/decode/parse, other attempt ID, provider/model mismatch, extraction failure, or non-accepted output cannot pass.

## Digest boundary

The contract validates digest syntax only. The future adapter must define the exact canonical output bytes handed to Provider Bank and compute SHA-256 over those bytes. This prototype does not hash model payloads, prove semantic equivalence, or establish that a supplied digest was actually computed from the accepted object. It intentionally avoids raw prompt/output, credentials, headers, and secret URL data in evidence records.

## Retry and winner selection

Attempt histories remain distinct. This gate does not select a retry winner. Integration must first provide an explicit selected-attempt decision, then bind adapter extraction and acceptance to that exact ID. A valid success on one attempt cannot make another attempt acceptable.

## Verification and limitations

Added transport_output_acceptance.py and tests/test_transport_output_acceptance.py with positive and adversarial cases: unmatched ID, provider/model cross-binding, incomplete extraction, Provider Bank rejection, failed/incomplete lifecycle, extra events, malformed digest, invalid boolean, and retry cross-binding.

GitHub source/test edits only; local test execution is unavailable. CI evidence must be inspected against the exact new head before any readiness claim. No real provider transport, adapter extraction, output hashing, acceptance hook, capture verifier, production branch, Render, registry, credentials, traffic, retry/quota/timeout policy, or activation was changed.
