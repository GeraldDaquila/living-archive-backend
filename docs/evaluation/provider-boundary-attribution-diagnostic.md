# Provider-boundary attribution diagnostic contract

This instrumentation is limited to isolated evaluation capture. It emits bounded metadata only and must not alter production visitor behavior, provider routing, retry policy, quota admission, answer text, candidate activation, or registry state.

## Receipt semantics
- `provider_invoked=true` is emitted only after the Provider Bank adapter boundary is entered.
- A successful `provider_response` receipt records provider, model, operation, and elapsed time.
- Pre-transport quota denial emits `provider_invoked=false` and a bounded reason.
- Capture attribution is accepted only when a successful receipt matches the route operation and final payload provider/model.
- Missing, mismatched, or failed receipts fail closed; the capture cannot be counted as attributable provider output.

## Data boundary
No prompts, visitor questions or answers, credentials, tokens, headers, or raw provider error text are recorded by the observer. The harness may separately fingerprint response text for evaluation lineage, but this observer only receives bounded metadata.

## Safety
Contract-only validation; no paid capture, production deployment, candidate activation, or Gold Star registry mutation.
