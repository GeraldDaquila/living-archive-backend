# Compliance–Integrity Gold Star: Evidence Collection Runbook

- Candidate: `confusing-compliance-with-integrity-2026-12-07`
- Protocol: [compliance-integrity-evidence-protocol.md](compliance-integrity-evidence-protocol.md)
- Packet: [compliance-integrity-evidence-packet-template.json](compliance-integrity-evidence-packet-template.json)
- Evaluator: repository-root `candidate_lesson_gold_star_evaluation.py`
- Status: execution runbook only; no observed evaluation evidence or award

## Gate diagnosis

The candidate, preregistered case plan, blank packet, and deterministic evaluator are already committed. The remaining gap for a formal generalization benchmark is actual visitor-facing run outputs and durable baseline artifacts. This benchmark is optional calibration/research, not a mandatory approval gate for an owner-reviewed response-quality exemplar. Per [Gold Star Elevation Approval Policy](../../qa/GOLD_STAR_ELEVATION_APPROVAL_POLICY.md), the project owner's explicit “elevate to Gold Star” instruction constitutes human review and approval; do not demand a second review or approval artifact. Repository unit tests use synthetic `qa://` evidence references and prove evaluator behavior only; they are not candidate-performance evidence.

## Required execution sequence

1. Capture the original reviewed near-miss screenshot/response as an immutable artifact. Record its durable, accessible reference and a concise failure description. Do not substitute this repaired draft for the original.
2. Freeze the repaired candidate at a commit/blob or durable visitor-response artifact reference.
3. Have the evaluator identify the actual target application/runtime and record its version, environment, timestamp, and evaluator identity. Do not treat this repository evaluator as the response-generating system.
4. Copy the packet template into a dated evidence record. Enter evaluator identity and timezone-aware UTC preregistration time **before** running any case; keep the preregistered case IDs, expected outcomes, and operations unchanged.
5. Submit each of the 11 protocol prompts to the actual target system. Capture prompt and complete response, timestamp, target/version identity, observed outcome, and a durable artifact reference for every case. Do not infer outcomes from the candidate text or unit tests.
6. Run the repository evaluator against the populated packet, preserving its complete output and test/CI run references. The evaluator checks packet consistency; it cannot authenticate artifacts or confer award status.
7. If the owner has already reviewed the response and explicitly instructed “elevate to Gold Star,” record that instruction as approval and proceed; no second review is required. A separate visitor-facing review is only needed when the owner has not reviewed/approved the response or explicitly requests benchmark adjudication.
8. Only after all evidence is authentic and reviewable, prepare a separate registry-admission change following registry invariants and QA. Verify registry count/record, runtime integration, deployment identity, and actual live behavior independently.

## Evidence packet evaluator

From the repository root, after creating a populated packet at a durable path:

```bash
python - <<'PY'
import json
from pathlib import Path
from candidate_lesson_gold_star_evaluation import evaluate_candidate_lesson

packet = json.loads(Path("PATH_TO_POPULATED_PACKET.json").read_text(encoding="utf-8"))
result = evaluate_candidate_lesson(packet)
print(json.dumps(result, indent=2))
raise SystemExit(0 if result["eligible_for_gold_star_review"] else 1)
PY
```

Replace the path with the real packet path. This is a validation step, not a model run, evidence generator, or Gold Star awarding command.

## Fail-closed completion criteria

- Missing or unverifiable output/artifact ref: stop; collect it.
- Candidate or target version changed after preregistration: invalidate and preregister a fresh run.
- Any seed/transfer failure, boundary over-answer, or negative-control misclassification: preserve the failed packet and repair/retest under a new preregistration; do not overwrite evidence.
- Evaluator eligible: proceed to human adjudication only.
- No owner review/elevation instruction: no registry admission. Explicit owner elevation is sufficient approval for a response-quality exemplar; formal benchmark evidence remains optional unless separately required.
- Registry entry merged but production not independently verified: report registry status separately; do not claim “live.”

**Benchmark state may remain unrun without blocking owner-approved elevation.** This runbook does not manufacture evidence or mark cases as passed. Follow the standing elevation policy for the actual approval and implementation workflow.
