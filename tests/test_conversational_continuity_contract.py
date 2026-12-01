from conversational_continuity_contract import build_conversational_continuity_instruction


def test_no_history_adds_no_continuity_instruction():
    assert build_conversational_continuity_instruction("What is the claim?", "") == ""


def test_followup_instruction_separates_context_from_evidence():
    instruction = build_conversational_continuity_instruction(
        "How does that source support the point?",
        "visitor: What does the doorway mean?\nGuide: The page suggests a framework."
    )
    assert "resolve references" in instruction
    assert "Repetition in an earlier Guide answer does not turn a claim into verified evidence" in instruction
    assert "Re-evaluate Archive evidence for the current question" in instruction
    assert "Treat an earlier doorway as a navigation lead, not as proof" in instruction
    assert "Do not claim persistent memory across sessions" in instruction


def test_instruction_requires_current_scope_and_source_support():
    instruction = build_conversational_continuity_instruction(
        "Does the cited Archive passage actually establish that conclusion?",
        "visitor: Explain the topic.\nGuide: The Archive describes a related concept."
    )
    for required in (
        "changes the claim, scope, domain, time frame",
        "Correct, qualify, or set aside a prior premise",
        "Distinguish direct source statements from cross-source synthesis and interpretation",
        "verified public Archive destination",
        "ask one focused clarification",
    ):
        assert required in instruction


def test_absent_question_adds_no_instruction():
    assert build_conversational_continuity_instruction("", "Guide: prior answer") == ""


def test_existing_composer_injects_the_contract_before_recent_history():
    from pathlib import Path

    source = (Path(__file__).resolve().parents[1] / "general_guide_composition.py").read_text(
        encoding="utf-8"
    )
    assert "from conversational_continuity_contract import build_conversational_continuity_instruction" in source
    assert "build_conversational_continuity_instruction(question, history_text)" in source
    assert source.index("build_conversational_continuity_instruction(question, history_text)") < source.index(
        'f"Recent conversation context, if any:'
    )


def test_unrelated_new_question_does_not_inherit_followup_instruction():
    assert build_conversational_continuity_instruction(
        "What is the capital of France?",
        "visitor: Tell me about the Archive doorway.\\nGuide: It introduces a topic."
    ) == ""


def test_followup_references_activate_the_instruction():
    assert build_conversational_continuity_instruction(
        "How does that source support the point?",
        "visitor: What does the doorway mean?\\nGuide: The page suggests a framework."
    )
    assert build_conversational_continuity_instruction(
        "Can you elaborate on the previous answer?",
        "Guide: Here is the earlier explanation."
    )
