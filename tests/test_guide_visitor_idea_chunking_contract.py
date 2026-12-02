"""Regression tests for visitor-friendly semantic idea chunking."""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def test_general_guide_contract_requires_semantic_chunks_without_a_fixed_template():
    source = (ROOT / "general_guide_composition.py").read_text(encoding="utf-8")
    required = (
        "IDEA-CHUNKING AND READER BREATHING ROOM",
        "Each paragraph should carry one main conceptual move",
        "blank line between units",
        "roughly 1–3 sentences per paragraph",
        "Preserve nuance, reasoning, and necessary qualifications",
        "do not manufacture sections",
    )
    for phrase in required:
        assert phrase in source
    assert "Do not impose a fixed number of paragraphs or a universal sequence" in source
    assert "VISITOR IDEA-CHUNKING AND READABILITY:" in source
    assert "The visitor should be able to pause after each idea" in source
    assert "give each stage its own short paragraph with a bold lead-in" in source
    assert "put each action in its own ordered-list item" in source


def test_guide_answer_css_gives_semantic_chunks_readable_spacing_and_mobile_rhythm():
    source = (
        ROOT / "wordpress/living-archive-answer-doorway-standard/assets/answer-doorway.css"
    ).read_text(encoding="utf-8")
    assert "#archive-response-text > p" in source
    assert "margin: 0 0 1.1em" in source
    assert "font-size: 19px !important" in source
    assert "font-size: 20px !important" in source
    assert "line-height: 1.75 !important" in source
    assert "@media (max-width: 700px)" in source
    assert "margin-bottom: 1.2em !important" in source
    assert "line-height: 1.78 !important" in source
    assert "#archive-response-text li" in source
    plugin = (ROOT / "wordpress/living-archive-answer-doorway-standard/living-archive-answer-doorway-standard.php").read_text(encoding="utf-8")
    assert "Version: 1.1.1" in plugin
    assert "define('LA_ANSWER_DOORWAY_VERSION', '1.1.1')" in plugin


def test_guide_answer_renderer_preserves_backend_semantic_boundaries_instead_of_splitting_sentences():
    source = (
        ROOT / "wordpress/living-archive-answer-doorway-standard/assets/guide-controller-v489.333.js"
    ).read_text(encoding="utf-8")
    assert "function renderGuideAnswerContent(" in source
    assert "marked.parse(text)" in source
    assert "target.replaceChildren" in source
    assert "text.split(/\\n{2,}/)" in source
    assert "text.split(/[^\\n.!?]+[.!?]/)" not in source


def test_substantive_single_block_is_rejected_but_chunked_answer_is_admitted():
    from general_guide_composition import _requires_visitor_idea_chunking

    sentences = [
        "Pain can be present without defining the whole person, because an experience is not the same thing as an identity.",
        "Naming the feeling creates a little distance, allowing someone to notice it without denying that it matters.",
        "The distinction also protects against the opposite mistake of suppressing pain or pretending it has disappeared.",
        "Other relationships, commitments, interests, and values remain part of a person's life while pain is present.",
        "A practical response can therefore acknowledge the feeling while keeping it in proportion to the wider self.",
        "This does not make the pain trivial; it makes room for the person to remain larger than the pain.",
    ]
    single_block = " ".join(sentences)
    chunked = "\n\n".join([" ".join(sentences[:2]), " ".join(sentences[2:4]), " ".join(sentences[4:])])

    assert len(single_block) >= 650
    assert _requires_visitor_idea_chunking(single_block)
    assert not _requires_visitor_idea_chunking(chunked)


def test_short_direct_answer_is_not_forced_into_multiple_paragraphs():
    from general_guide_composition import _requires_visitor_idea_chunking

    assert not _requires_visitor_idea_chunking(
        "Pain is an experience a person can acknowledge without treating it as their entire identity."
    )


def test_final_visitor_renderer_reflows_long_single_block_answers_without_losing_inline_markup():
    source = (
        ROOT / "wordpress/living-archive-answer-doorway-standard/assets/answer-doorway.js"
    ).read_text(encoding="utf-8")
    assert "function formatLongSingleBlockParagraphs(root)" in source
    assert "source.length < 650" in source
    assert "matches.length < 5" in source
    assert "cloneMappedRange(map, bounds.start, bounds.end)" in source
    assert "root.childNodes || []" in source
    assert "paragraph.textContent = chunk" in source
    assert "formatLongSingleBlockParagraphs(target);" in source
    assert "formatLongSingleBlockParagraphs(target);" in source
    assert "formatInlineOrderedSteps(target);" in source
    assert "function attachAnswerObserver(target)" in source
    assert "document.documentElement.dataset.laAnswerDiscoveryObserver" in source
    assert "discoveryObserver.observe(document.documentElement, { childList: true, subtree: true })" in source
    assert "characterData: true" in source
    assert "version: '1.1.0'" in source
    css = (ROOT / "wordpress/living-archive-answer-doorway-standard/assets/answer-doorway.css").read_text(encoding="utf-8")
    assert "Answer + Doorway Standard v1.1.1" in css
    assert "p.la-visitor-paragraph-chunk { margin-bottom: 1.2em" in css


def test_source_contradiction_composition_has_an_explicit_classification_and_doorway_boundary():
    source = (ROOT / "general_guide_composition.py").read_text(encoding="utf-8")
    assert source.count("SOURCE CONTRADICTION EVALUATION:") >= 2
    assert "a contradiction is established only when both claims cannot be true under the same conditions" in source
    assert "otherwise the result remains unresolved because the evidence is insufficient" in source
    assert "never compress the whole method into one paragraph" in source
    assert "otherwise omit the doorway rather than using thematic adjacency as proof of relevance" in source


def test_source_contradiction_doorway_requires_a_direct_method_resource():
    from general_guide_composition import (
        _select_direct_source_contradiction_doorway,
        _is_source_contradiction_question,
    )

    question = (
        "A source appears internally inconsistent. What checks should the Guide "
        "perform before calling it a contradiction?"
    )
    assert _is_source_contradiction_question(question)
    assert _select_direct_source_contradiction_doorway([
        {
            "title": "The Adaptive Filipino",
            "url": "https://geralddaquila.com/fixture-adaptive-filipino/",
            "text": (
                "This essay explores agency, systemic resistance, and how to hold "
                "a complex system in view without rushing to judgment."
            ),
        }
    ]) == {"doorway_title": "", "doorway_url": ""}
    assert _select_direct_source_contradiction_doorway([
        {
            "title": "Analytical Procedure",
            "url": "https://geralddaquila.com/fixture-source-evaluation/",
            "text": (
                "Compare source claims and passages, checking whether they can "
                "both be true under the same conditions."
            ),
        }
    ]) == {
        "doorway_title": "Analytical Procedure",
        "doorway_url": "https://geralddaquila.com/fixture-source-evaluation/",
    }


def test_source_contradiction_doorway_omission_runs_after_all_selection_paths():
    source = (ROOT / "general_guide_composition.py").read_text(encoding="utf-8")
    selection = source.index("# Doorway selection is deterministic and independent of provider compliance.")
    omission = source.index("_select_direct_source_contradiction_doorway(documents)")
    final = source.index("provider_candidate_response = candidate.pop", omission)
    assert selection < omission < final
    assert 'candidate["doorway_decision"] = (' in source[omission:final]
    assert '"selected" if direct_source_doorway["doorway_title"] else "omit"' in source[omission:final]
