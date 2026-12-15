import copy
from recovery_receipt_contract import issue_recovery_receipt, validate_recovery_receipt


def _payload():
    return {"ok": True, "response": "Bounded recovery answer.", "response_provenance": {"class": "deterministic_recovery", "provider": "test", "llm_invoked": False}}


def test_receipt_binds_query_answer_and_provenance():
    p = _payload()
    receipt = issue_recovery_receipt("Why does this matter?", p, {"status": "recovered", "answer_recovered": True, "recovery_kind": "test"})
    p["visitor_transport_recovery"] = receipt
    assert validate_recovery_receipt("Why does this matter?", p, receipt)
    assert not validate_recovery_receipt("Different question", p, receipt)
    changed = copy.deepcopy(p)
    changed["response"] += " Changed."
    assert not validate_recovery_receipt("Why does this matter?", changed, receipt)
    changed = copy.deepcopy(p)
    changed["response_provenance"]["provider"] = "other"
    assert not validate_recovery_receipt("Why does this matter?", changed, receipt)


def test_legacy_unbound_receipt_fails_closed():
    assert not validate_recovery_receipt("q", _payload(), {"status": "recovered", "answer_recovered": True})
