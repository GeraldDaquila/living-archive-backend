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
    if not isinstance(payload, dict):
        return payload, int(status_code)

    gate_contracts = (
        (
            "t4_source_precedence_terminal_gate",
            "constitutional_source_precedence_contract",
            "enforce_t4_source_precedence_response",
        ),
        (
            "source_contradiction_terminal_gate",
            "source_contradiction_response_contract",
            "enforce_source_contradiction_response_contract",
        ),
        (
            "archive_evidence_insufficiency_terminal_gate",
            "archive_evidence_insufficiency_contract",
            "enforce_archive_evidence_insufficiency_response",
        ),
        (
            "calibration_set_two_terminal_gate",
            "calibration_set_two_response_contract",
            "enforce_calibration_set_two_remaining_response",
        ),
    )

    selected = None
    for gate_key, module_name, validator_name in gate_contracts:
        gate = payload.get(gate_key)
        if (
            isinstance(gate, dict)
            and gate.get("status") == "deterministic_baseline_restored"
            and gate.get("provider_candidate_admitted") is False
            and gate.get("gold_star_admission") is False
        ):
            selected = (gate_key, module_name, validator_name)
            break

    if selected is None:
        return payload, int(status_code)

    response = str(payload.get("response") or payload.get("answer") or "").strip()
    if not response:
        return payload, int(status_code)

    gate_key, module_name, validator_name = selected
    module = __import__(module_name, fromlist=[validator_name])
    validator = getattr(module, validator_name)
    # A terminal gate is not enough on its own: independently confirm that the
    # final serialized text now passes the same question-specific contract.
    if validator(question, response) is not None:
        return payload, int(status_code)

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
        "recovery_source": gate_key,
        "http_status_restored": True,
        "semantic_certification": False,
        "canonical_attribution": False,
        "gold_star_admission": False,
    }
    return restored, 200


__all__ = ["restore_calibration_set_two_transport"]
