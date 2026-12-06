# WP3 Run 39 — Provider Divergence Diagnostic and Capture Design

**Date:** 2026-12-06  
**Status:** Evidence addendum / proposed next diagnostic; not runtime change  
**Run:** [GitHub Actions 47598782053](https://github.com/GeraldDaquila/living-archive-backend/actions/runs/47598782053)  
**Main dispatch commit:** `17e60704ba8bc26ece1a119c88ec25f62babd204`  
**Runtime source SHA-256 reported by both residences:** `6204e0919fcb87820c6fb82ea0e970d285cee28187ced2e4b35f7f1b5f2b9e88`

## Observed facts

- The workflow executes the primary capture first and the secondary mirror capture second in one GitHub Actions job.
- Each capture calls the residence's live `/api/query` endpoint and classifies the final response from returned provenance.
- Run 39 reports both residences at `v489.315`, the same source fingerprint, and the same application-source SHA-256.
- The ordinary provider probe returned an attributable NVIDIA Nemotron 3.5 Lightning response on primary, but a deterministic recovery on mirror (`llm_invoked=false`).
- Both residence reports also contain one attributable held-out LLM capture. Thus mirror's provider path was not universally unavailable throughout the run.
- The workflow captures the final response and provenance, but does not emit the full candidate arbitration trace (eligible candidates, health/cooldown tier, admission result, provider attempt outcome, fallback sequence, and terminal reason) for this probe.
- Provider Bank's General Guide arbitration uses live/dynamic health, prior success/failure, latency prediction, quality history, and configured priority; provider availability and bounded fallback can change the final response path.

## What this does and does not establish

**Established:** a request-level provider-path divergence occurred between the two residences during this capture.

**Not established:** a persistent mirror outage; a configuration defect; quota exhaustion; provider cooldown; a route eligibility bug; or any quality advantage of primary over mirror. The current artifact does not include enough arbitration detail to identify which of those caused the specific probe outcome.

The residences' common source SHA/version/fingerprint establish source-content alignment for the reported application manifest, not identical live provider-health state, environment, secret validity, quota, network, or provider availability. The differing deployment-commit identity fields should not be treated as an application-source mismatch without separately verifying their semantics.

## Root-cause hypotheses to discriminate

1. Residence-specific provider environment/credential or upstream access difference.
2. Dynamic provider health/cooldown or shared-health-state divergence at probe time.
3. Provider quota/admission denial or transient timeout/empty response followed by bounded fallback.
4. Candidate ordering or request-specific contract/repair rejection leading to deterministic terminal recovery.
5. Runtime environment differences not covered by the source manifest identity.

These are hypotheses only; run 39 does not select among them.

## Smallest safe diagnostic improvement

Add a privacy-minimized, content-free provider arbitration trace to the capture report for the ordinary probe and held-out captures. For each attempted candidate, record only:

- provider/model identifier (or approved redacted lane identifier);
- eligibility/capability decision;
- health state and half-open status as observed at selection;
- quota/admission result category;
- attempt outcome category (success, timeout, HTTP/upstream error, empty output, parse/contract rejection);
- elapsed time bucket, fallback ordinal, and terminal recovery reason;
- request correlation ID, residence label, runtime source identity, and capture timestamp.

Do not record prompts, visitor answer text, secrets, raw provider error bodies, or unbounded diagnostic payloads.

## Experiment design before another live capture

- Keep provider configuration, quotas, and deployment unchanged.
- Capture residence-level health/configuration diagnostics separately, without exposing secrets.
- Use a pre-approved, low-volume probe set and record primary/mirror outcomes independently; avoid assuming sequential order is a controlled matched experiment.
- Where safe and supported, alternate residence order across repeated bounded runs to detect order/time confounding; do not force provider calls or reset live health state merely to produce a matched result.
- Treat provider attribution and route disposition as operational results. Human blind review remains necessary for answer quality.
- Stop and report if provider calls are denied, health state changes materially, or capture would exceed the authorized budget.

## Gate disposition

Run 39 remains **diagnostic evidence, not Gate 3 pass**. The next useful step is instrumentation and a bounded diagnosis of the request-level path, not provider quota changes, forced LLM calls, or a certification claim.
