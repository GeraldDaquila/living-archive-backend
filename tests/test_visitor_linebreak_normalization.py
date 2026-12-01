import general_guide_composition as composition


def test_literal_escaped_linebreaks_are_normalized_in_both_answer_aliases():
    payload = {
        "response": r"First paragraph.\n\nSecond paragraph.",
        "answer": r"First paragraph.\n\nSecond paragraph.",
        "intent": "BASIC_INQUIRY",
    }
    normalized = composition._normalize_visitor_response_payload(payload)
    assert normalized is not payload
    assert normalized["response"] == "First paragraph.\n\nSecond paragraph."
    assert normalized["answer"] == normalized["response"]


def test_carriage_return_and_mixed_literal_linebreaks_are_normalized():
    value = r"First line.\r\nSecond line.\rThird line."
    assert composition._normalize_escaped_visitor_linebreaks(value) == (
        "First line.\nSecond line.\nThird line."
    )


def test_payload_identity_is_preserved_when_no_normalization_is_needed():
    payload = {"response": "One paragraph.", "answer": "One paragraph."}
    assert composition._normalize_visitor_response_payload(payload) is payload


def test_safety_interrupt_payload_is_not_normalized_or_replaced():
    payload = {
        "intent": "SAFETY_INTERRUPT",
        "response": r"Safety content.\n\nSecond line.",
        "answer": r"Safety content.\n\nSecond line.",
    }
    assert composition.apply_terminal_response_contract("help", payload) is payload
    assert payload["response"] == r"Safety content.\n\nSecond line."


def test_terminal_boundary_normalizes_visitor_answer_before_other_checks():
    payload = {
        "intent": "BASIC_INQUIRY",
        "response": r"Photosynthesis converts light energy into chemical energy.\n\nIt stores energy in sugars.",
        "answer": r"Photosynthesis converts light energy into chemical energy.\n\nIt stores energy in sugars.",
    }
    result = composition.apply_terminal_response_contract(
        "What is photosynthesis?", payload
    )
    assert result["response"] == (
        "Photosynthesis converts light energy into chemical energy.\n\nIt stores energy in sugars."
    )
    assert result["answer"] == result["response"]
