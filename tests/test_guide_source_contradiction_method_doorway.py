"""Doorway abstention for general source-contradiction method questions."""
import main

QUERY = "A source appears internally inconsistent. What checks should the Guide perform before calling it a contradiction?"

def _payload():
    doorway = {"title": "The Adaptive Filipino", "url": "https://geralddaquila.com/the-adaptive-filipino/", "rationale": "A related perspective for further exploration."}
    return {"response": "Compare terms, scope, context, qualifications, and reconciliation.", "recommendation": doorway, "canonical_doorway": doorway, "authoritative_doorway": doorway, "doorway_title": doorway["title"], "doorway_url": doorway["url"], "doorway_rationale": doorway["rationale"]}

def _assert_omitted(result):
    for key in ("recommendation", "canonical_doorway", "authoritative_doorway", "doorway_title", "doorway_url", "doorway_rationale"):
        assert result.get(key) is None
    assert result["doorway_decision"] == "omit"
    assert result["doorway_selection_status"] == "AUTHORIZED_OMISSION"
    assert result["doorway_selection_source"] == "general_source_contradiction_method_contract"
    assert result["navigation_suppressed_by_task_contract"] is True

def test_terminal_policy_suppresses_tangential_resource():
    _assert_omitted(main._guide_enforce_terminal_doorway_policy(_payload(), QUERY))

def test_direct_restore_cannot_resurrect_tangential_resource():
    _assert_omitted(main._guide_restore_verified_doorway(_payload(), QUERY))

def test_explicit_archive_resource_request_remains_eligible():
    assert main._guide_source_contradiction_method_doorway_contract(_payload(), QUERY + " Which Archive resource should I read?") is None

def test_unrelated_math_contradiction_is_not_captured():
    assert main._guide_source_contradiction_method_doorway_contract(_payload(), "How do I resolve a contradiction in a mathematical proof?") is None
