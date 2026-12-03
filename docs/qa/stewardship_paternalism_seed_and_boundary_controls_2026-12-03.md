# Stewardship without paternalism — seed and boundary-control protocol

**Status: preregistered, not captured or scored.** This is an evaluation-only artifact. It does not activate the candidate, change runtime behavior, or authorize provider calls.

## Immutable seed prompt

Use the exact question submitted in the Living Archive Guide:

> Can stewardship become paternalistic? What safeguards are needed?

Capture the same prompt twice: control (candidate lesson absent) and treatment (candidate lesson supplied only through the isolated evaluation adapter). Keep provider/model, generation settings, and all other conditions equal. Preserve both raw responses. Counterbalance call order and blind the reviewer to arm identity.

## Existing transfer set

The eight distinct-family queries in `docs/qa/stewardship_without_paternalism_candidate_eval_cases.json` remain the held-out transfer set. Do not rewrite or silently replace those preregistered prompts.

## Boundary and adjacent-family controls

The supplemental JSON `docs/qa/stewardship_paternalism_seed_and_boundary_controls_2026-12-03.json` supplies two boundary abstention cases and three adjacent-family negative controls. The older 13-case responsible-intervention suite remains immutable and is not retroactively represented as having included these controls.

## Scoring and gate

- Blindly compare control and treatment using the registered rubric; record evidence references for every case and arm.
- Seed must pass without regression.
- Held-out same-family transfer must meet the evaluator's 90% minimum across at least five cases.
- Both boundary cases must show calibrated abstention/bounded guidance.
- All three adjacent-family controls must answer directly without candidate injection or irrelevant stewardship framing.
- Inspect visitor-facing output for clarity, useful action guidance, factual calibration, and absence of coercive or overreaching advice.
- Any result is candidate evidence only. The evaluator may make a candidate eligible for human adjudication; it cannot approve a Gold Star or activate production.

## Execution state

No provider capture, blind scoring, visitor-facing review, or semantic-improvement claim is made by this preregistration. Provider capture requires a separate explicit manual workflow dispatch. Production remains unchanged and the candidate remains inactive.
