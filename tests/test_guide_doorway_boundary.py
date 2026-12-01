"""Visitor-facing doorway regression tests."""
import asyncio
import json


async def _capture_json_boundary(payload):
    import main
    events = []

    async def send(event):
        events.append(event)

    await main._use_send_json(send, payload)
    body = next(event["body"] for event in events if event["type"] == "http.response.body")
    return json.loads(body.decode("utf-8"))


def test_organizational_learning_doorway_survives_final_visitor_boundary():
    result = asyncio.run(_capture_json_boundary({
        "query": "How do organizations create conditions for learning from failure?",
        "response": "stale answer without navigation",
        "recommendation": None,
    }))
    doorway = result["recommendation"]
    assert doorway["title"] == "The Social Architecture of Thriving: Conditions That Allow Human Potential to Expand"
    assert doorway["url"] == "https://geralddaquila.com/2026/06/15/the-social-architecture-of-thriving-conditions-that-allow-human-potential-to-expand/"
    assert result["canonical_doorway"] == doorway


def test_community_rule_design_selects_verified_barangay_governance_doorway_before_generic_candidates():
    import main

    query = "How should a community decide whether limits on personal liberty are justified by shared obligations and risks?"
    expected = {
        "title": "The Barangay Before the State: Human-Scale Governance in Practice",
        "url": "https://geralddaquila.com/2026/09/21/the-barangay-before-the-state-human-scale-governance-in-practice/",
    }

    selected = main._community_rule_design_canonical_doorway(query)
    assert selected["title"] == expected["title"]
    assert selected["url"] == expected["url"]
    assert "community decision-making" in selected["rationale"]
    assert main._general_guide_authoritative_doorway(
        query, {"_doorway_selection_trace": {}}
    )["url"] == expected["url"]
    assert main._boundary_canonical_doorway(
        {"recommendation": None}, query
    )["url"] == expected["url"]
    assert main._verified_archive_doorway_fallback(
        query,
        [{"title": "ARK-004: Post-Fiat Trade — The Community Ledger SOP",
          "url": "https://geralddaquila.com/2026/05/02/ark-004-post-fiat-trade-the-community-ledger-sop/",
          "text": "A community ledger for post-fiat trade and exchange."}],
        {"risk": True, "action": "risk"},
    )["url"] == expected["url"]


def test_community_rule_doorway_family_does_not_capture_post_fiat_ledger_questions():
    import main

    query = "How should a community use a shared ledger to exchange goods in a post-fiat economy?"
    assert main._community_rule_design_canonical_doorway(query) is None


def test_unmapped_risk_query_does_not_receive_a_late_generic_doorway():
    import main

    query = "What should I do if I face immediate physical danger?"
    candidate = {
        "title": "ARK-004: Post-Fiat Trade — The Community Ledger SOP",
        "url": "https://geralddaquila.com/2026/05/02/ark-004-post-fiat-trade-the-community-ledger-sop/",
        "text": "A community ledger for post-fiat trade and exchange.",
    }
    assert main._verified_archive_doorway_fallback(
        query, [candidate], {"risk": True, "action": "risk"}
    ) is None


def test_abstract_consequential_uncertainty_keeps_its_verified_doorway():
    import main

    query = "How should I make responsible choices when consequences matter but the future is uncertain?"
    doorway = main._verified_archive_doorway_fallback(
        query, [], main._base._inquiry_profile(query)
    )
    assert doorway is not None
    assert doorway["title"] == "Sovereign Sensemaking Compass"
    assert doorway["url"] == "https://geralddaquila.com/the-sovereign-sensemaking-compass/"




def test_explicit_no_doorway_request_overrides_community_rule_family_mapping():
    import main

    query = (
        "How should a community decide whether limits on personal liberty are justified "
        "by shared obligations and risks? Please don't include links or resources."
    )
    assert main._select_verified_doorway_conceptual_family(query) is None
    assert main._general_guide_authoritative_doorway(
        query, {"_doorway_selection_trace": {}}
    ) is None
    assert main._select_guide_node_fallback_doorway(query) is None
    assert main._verified_archive_doorway_fallback(
        query, [], {"risk": True, "action": "risk"}
    ) is None
    assert main._boundary_canonical_doorway(
        {"recommendation": None}, query
    ) is None


def test_evidence_gate_rejection_blocks_independent_canonical_fallback():
    import main

    query = "How can I understand a difficult transition without adopting a worldview?"
    candidate = (
        "Title: The Trauma of Separation from Source: Reclaiming the Soul's Original Wholeness\\n"
        "URL: https://geralddaquila.com/example-specialized-resource/\\n"
        "Content: A specialized worldview explanation."
    )
    payload = {
        "recommendation": None,
        "canonical_link_context": candidate,
        "question_evidence_fit_unavailable": True,
    }
    assert main._boundary_canonical_doorway(payload, query) is None


def test_evidence_gate_rejection_is_terminal_at_final_json_boundary():
    result = asyncio.run(_capture_json_boundary({
        "query": "How can I understand a difficult transition without adopting a worldview?",
        "response": "A neutral answer that preserves the visitor's agency.",
        "recommendation": {
            "title": "The Trauma of Separation from Source",
            "url": "https://geralddaquila.com/example-specialized-resource/",
        },
        "canonical_doorway": {
            "title": "The Trauma of Separation from Source",
            "url": "https://geralddaquila.com/example-specialized-resource/",
        },
        "authoritative_doorway": {
            "title": "The Trauma of Separation from Source",
            "url": "https://geralddaquila.com/example-specialized-resource/",
        },
        "doorway_title": "The Trauma of Separation from Source",
        "doorway_url": "https://geralddaquila.com/example-specialized-resource/",
        "doorway_decision": "omit",
        "doorway_selection_status": "EVIDENCE_GATE_REJECTED",
        "doorway_selection_evaluated": True,
        "doorway_selection_source": "substantive_evidence_gate",
    }))
    for key in (
        "recommendation", "canonical_doorway", "authoritative_doorway",
        "doorway", "doorway_title", "doorway_url", "doorway_rationale",
        "recommendation_title", "recommendation_url",
        "recommendations", "canonical_recommendation", "archive_doorway",
        "recommendation_canonical_primary", "recommendation_canonical_secondary",
        "recommendation_canonical", "recommended_resource", "recommended_resources",
    ):
        assert result.get(key) is None, key
    assert result["doorway_decision"] == "omit"
    assert result["doorway_selection_status"] == "EVIDENCE_GATE_REJECTED"
    assert result["doorway_selection_source"] == "substantive_evidence_gate"



def test_evidence_gate_rejection_survives_late_conceptual_family_restoration():
    result = asyncio.run(_capture_json_boundary({
        "query": (
            "How should a community decide whether limits on personal liberty "
            "are justified by shared obligations and risks?"
        ),
        "response": "A neutral answer that preserves the visitor's agency.",
        "recommendation": None,
        "doorway_selection_status": "EVIDENCE_GATE_REJECTED",
        "doorway_selection_evaluated": True,
        "doorway_selection_source": "substantive_evidence_gate",
    }))
    for key in (
        "recommendation", "canonical_doorway", "authoritative_doorway",
        "doorway", "doorway_title", "doorway_url", "doorway_rationale",
        "recommendation_title", "recommendation_url",
    ):
        assert result.get(key) is None, key
    assert result["doorway_decision"] == "omit"
    assert result["doorway_selection_status"] == "EVIDENCE_GATE_REJECTED"
