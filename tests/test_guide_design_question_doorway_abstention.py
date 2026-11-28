"""Guide-design questions must not receive self-referential or weak doorways."""

import general_guide_composition as composition


def test_guide_design_question_is_recognized():
    assert composition._is_guide_design_question(
        "How should the Guide offer a small, reversible experiment and a way to reflect on the result?"
    )


def test_ordinary_visitor_question_is_not_misclassified():
    assert not composition._is_guide_design_question(
        "How can I turn an insight into one useful action this week?"
    )


def test_guide_design_question_rejects_all_retrieved_doorways():
    documents = [{
        "title": "A Practical Guide to Waiting",
        "url": "https://geralddaquila.com/practical-guide-to-waiting/",
        "content": "A guide to waiting, patience, reflection, and next steps.",
        "score": 0.99,
    }]
    result = composition._select_verified_recovery_doorway(
        "How should the Guide offer a small, reversible experiment and a way to reflect on the result?",
        documents,
    )
    assert result == {"doorway_title": "", "doorway_url": ""}


def test_guide_design_prompt_requires_abstention_not_forced_engagement():
    prompt = composition._build_general_guide_system_prompt(
        "How should the Guide offer a small, reversible experiment and a way to reflect on the result?"
    )
    assert "GUIDE-DESIGN / META-QUESTION DOORWAY ABSTENTION" in prompt
    assert "do not replace it with promotional navigation" in prompt
