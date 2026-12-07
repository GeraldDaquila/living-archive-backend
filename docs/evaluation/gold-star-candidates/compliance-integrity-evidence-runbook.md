# Compliance–Integrity Gold Star: Evidence Collection Runbook

- Candidate: `confusing-compliance-with-integrity-2026-12-07`
- Protocol: [compliance-integrity-evidence-protocol.md](compliance-integrity-evidence-protocol.md)
- Packet: [compliance-integrity-evidence-packet-template.json](compliance-integrity-evidence-packet-template.json)
- Evaluator: repository-root `candidate_lesson_gold_star_evaluation.py`
- Status: execution runbook only; no observed evaluation evidence or award

## Gate diagnosis

The candidate, preregistered case plan, blank packet, and deterministic evaluator are already committed. The remaining gap is not another schema or test fixture: no actual visitor-facing run outputs, durable source/baseline artifacts, reviewer inspection, or explicit user approval are recorded. Repository unit tests use synthetic `qa://` evidence references and prove evaluator behavior only; they are not candidate-performance evidence.

## Required execution sequence

1. Capture the original reviewed near-miss screenshot/response as an immutable artifact. Record its durable, accessible reference and a concise failure description. Do not substitute this repaired draft for the original.
2. Freeze the repaired candidate at a commit/blob or durable visitor-response artifact reference.
3. Have the evaluator identify the actual target application/runtime and record its version, environment, timestamp, and evaluator identity. Do not treat this repository evaluator as the response-generating system.
4. Copy the packet template into a dated evidence record. Enter evaluator identity and timezone-aware UTC preregistration time **before** running any case; keep the preregistered case IDs, expected outcomes, and operations unchanged.
5. Submit each of the 11 protocol prompts to the actual target system. Capture prompt and complete response, timestamp, target/version identity, observed outcome, and a durable artifact reference for every case. Do not infer outcomes from the candidate text or unit tests.
6. Run the repository evaluator against the populated packet, preserving its complete output and test/CI run references. The evaluator checks packet consistency; it cannot authenticate artifacts or confer award status.
7. Arrange a real visitor-facing review of the repaired response and preserve its artifact reference. Obtain explicit approval from the authorized human and preserve the approval record.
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
- No visitor review or explicit approval: no registry admission.
- Registry entry merged but production not independently verified: report registry status separately; do not claim “live.”

**Current state remains blocked.** This runbook reduces ambiguity about the next action but does not manufacture missing external evidence, mark cases as passed, or claim approval.
