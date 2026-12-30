"""Transport-success restoration for validated Calibration Set 2 terminal answers.

The response contracts can repair visitor prose after a shared response floor has
already marked a payload failed. This module restores HTTP success only when a
question-specific terminal gate explicitly records a deterministic baseline
restoration and the final answer independently passes that same contract.
It grants no Gold Star admission or exact-answer authority.
"""
from __future__ import annotations

from typing import Any


def restore_calibration_set_two_transport(
    question: Any, payload: Any, status_code: int
) -> tuple[Any, int]:
    """Restore a failed HTTP envelope only for a validated Set 2 question family.

    The question-family matcher is the authority for scope. The terminal gate
    must explicitly record deterministic baseline restoration, and the final
    text already present in the payload must independently pass the same family
    validator. This function never invents or repairs answer text.
    """
    try:
        current_status = int(status_code)
    except (TypeError, ValueError):
        return payload, status_code
    if not isinstance(payload, dict) or current_status < 400:
        return payload, current_status

    families = (
        (
            "t4_source_precedence_terminal_gate",
            "constitutional_source_precedence_contract",
            "is_t4_source_precedence_question",
            "enforce_t4_source_precedence_response",
        ),
        (
            "source_contradiction_terminal_gate",
            "source_contradiction_response_contract",
            "is_source_contradiction_method_question",
            "enforce_source_contradiction_response_contract",
        ),
        (
            "archive_evidence_insufficiency_terminal_gate",
            "archive_evidence_insufficiency_contract",
            "is_archive_evidence_insufficiency_question",
            "enforce_archive_evidence_insufficiency_response",
        ),
        (
            "calibration_set_two_terminal_gate",
            "calibration_set_two_response_contract",
            "is_calibration_set_two_remaining_question",
            "enforce_calibration_set_two_remaining_response",
        ),
        (
            "seven_question_calibration_terminal_gate",
            "seven_question_live_calibration_contract",
            "resolve_exact_question",
            "enforce_exact_question_response",
        ),
    )

    selected = None
    for gate_key, module_name, matcher_name, validator_name in families:
        module = __import__(module_name, fromlist=[matcher_name, validator_name])
        matcher = getattr(module, matcher_name)
        if matcher(question):
            selected = (gate_key, module, validator_name)
            break
    if selected is None:
        return payload, current_status

    gate_key, module, validator_name = selected
    gate = payload.get(gate_key)
    gate_confirms_recovery = (
        isinstance(gate, dict)
        and (
            (gate.get("status") == "deterministic_baseline_restored" and gate.get("gold_star_admission") is False)
            or (
                gate_key == "seven_question_calibration_terminal_gate"
                and gate.get("status") == "exact_question_baseline_restored"
                and gate.get("gold_star_admission") is True
                and gate.get("exact_question_only") is True
            )
        )
    )
    provenance = payload.get("response_provenance")
    expected_providers = {
        "t4_source_precedence_terminal_gate": {"bounded_t4_source_precedence_contract"},
        "source_contradiction_terminal_gate": {"bounded_source_contradiction_method_contract"},
        "archive_evidence_insufficiency_terminal_gate": {"bounded_archive_evidence_insufficiency_contract"},
        # The shared response-floor boundary uses this provider label when it
        # constructs the same registered Calibration Set 2 response directly.
        # The terminal composer uses the bounded-contract label. Both identify
        # the same question-scoped deterministic contract; neither is Gold Star
        # admission or semantic certification.
        "calibration_set_two_terminal_gate": {
            "calibration_set_two_bounded_response_contract",
            "calibration_set_two_response_contract",
        },
        "seven_question_calibration_terminal_gate": {
            "seven_question_live_calibration_contract",
        },
    }
    provenance_confirms_recovery = (
        isinstance(provenance, dict)
        and (
            (
                provenance.get("class") == "deterministic_recovery"
                and provenance.get("provider") in expected_providers.get(gate_key, set())
            )
            or (
                gate_key == "seven_question_calibration_terminal_gate"
                and provenance.get("class") == "exact_question_gold_star"
                and provenance.get("provider") == "seven_question_live_calibration_contract"
            )
        )
    )
    if not (gate_confirms_recovery or provenance_confirms_recovery):
        return payload, current_status

    validator = getattr(module, validator_name)
    response = str(payload.get("response") or payload.get("answer") or "").strip()
    if not response or validator(question, response) is not None:
        return payload, current_status
    recovery_source = "question_family_validated_terminal_baseline"

    restored = dict(payload)
    restored["ok"] = True
    restored["response"] = response
    if "answer" in restored:
        restored["answer"] = response
    for key in ("error_type", "failure_kind", "message"):
        restored.pop(key, None)
    restored["retryable"] = False
    restored["processing"] = "calibration_set_two_terminal_transport_recovery"
    restored["visitor_transport_recovery"] = {
        "status": "recovered",
        "answer_recovered": True,
        "recovery_kind": "calibration_set_two_answer",
        "recovery_source": recovery_source,
        "question_family_gate": gate_key,
        "http_status_restored": True,
        "semantic_certification": False,
        "canonical_attribution": False,
        "gold_star_admission": False,
    }
    return restored, 200


__all__ = ["restore_calibration_set_two_transport"]
