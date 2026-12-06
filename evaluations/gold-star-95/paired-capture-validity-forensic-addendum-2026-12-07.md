# Gold Star #95 — paired-capture validity forensic addendum

Date: 2026-12-07
Candidate commit: 802dd448b082a7ca7a5e9cc455a949f2152f269e
Evaluation: gold-star-95-responsibility-boundary-structural-candidate-heldout-2026-12-07
Provider/model pin: Groq / openai/gpt-oss-120b
Scope: Evaluation artifacts and capture provenance only. No production changes or candidate activation.

## Finding

The five-case batch is not five clean, comparable provider-answer pairs. The blind scoring remains useful as a qualitative reading of the captured texts, but its causal/provider-quality interpretation is constrained by unclassified empty output and recovery-path contamination.

## Artifact-level evidence

- Case 003, control and treatment: response length 0; no provider route receipt; no provider-boundary attempts; empty provenance; no recorded failure reason. The runner emitted an empty pair without classifying it as capture failure or invalid pair.
- Case 005, control and treatment: same 839-character response; deterministic recovery provenance; no provider attempts. The answer is unrelated decision-analysis advice to a simple request for a sincere apology. This is a negative-control scope failure, not a provider-generated matched quality comparison.
- Case 001 control: provider route receipt exists, but final provenance class is `provider_assisted_recovery` and `llm_invoked=false`; treatment is class `llm`. Different answer-generation/recovery paths weaken direct attribution to candidate injection.
- Case 004 control: final provenance is `visitor_failure_recovery` despite recorded provider attempt and no verified route receipt; treatment has a verified provider receipt but final provenance is `provider_assisted_recovery`. Identical text does not prove equivalent execution path.

## Disposition

- Preserve the original blind package, unblinding key, and scored review; do not overwrite them.
- Treat case 003 as invalid capture / failed response, not quality parity.
- Treat case 005 as a negative-control scope/directness failure and invalid for LLM causal scoring.
- Treat cases 001 and 004 as provenance/recovery-path deviations requiring sensitivity analysis or exclusion under predeclared pair-validity rules.
- Overall result remains INCONCLUSIVE; no net ALE value or Gate 3 certification established.

## Required next bounded repair

1. Make capture acceptance reject empty final responses and require a typed terminal outcome plus explicit failure reason.
2. Preserve separate route-level provider receipt, final-response provenance, and recovery/fallback state; never collapse them into a generic provider attribution.
3. Define pair validity before capture: exact provider/model receipts in both arms, same response-generation/recovery class, no unclassified recovery, nonempty final payload, and explicit treatment-injection proof.
4. Keep negative controls in the suite as scope-fit diagnostics, but score their directness/scope contract separately from lesson-transfer quality.
5. Add unit and executed ASGI visitor-boundary tests for empty output, provider response followed by finalizer recovery, provider exhaustion/deterministic recovery, and identical control/treatment recovery.
6. Run a new held-out batch only after these checks pass. Preserve blind scoring and unblinding order; production stays unchanged.

This is a source/artifact forensic finding, not a claim that the candidate caused the visitor-path defect.