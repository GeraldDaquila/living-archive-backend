"""Conservative, source-independent question-sensitive Gold Star contracts.

A heuristic pass is never a semantic certification. Unknown tasks and fact
accuracy remain review-required; observable violations can be rejected.
"""
from __future__ import annotations
import re
from typing import Any

from inquiry_family_transfer_contract import classify_inquiry_family
from discernment_under_overload_contract import (
    is_discernment_under_overload_question,
    evaluate_discernment_under_overload_response,
)
from cultural_symbol_interpretation_contract import (
    is_cultural_symbol_interpretation_question,
    evaluate_cultural_symbol_interpretation_response,
)

from institutional_learning_failure_contract import (
    institutional_learning_failure_response_checks,
    is_institutional_learning_failure_question,
)

VERSION = "1.8"
_PATTERNS = {
    "explicit_no_handoff": re.compile(r"\b(?:do not|don't|without|no)\b.{0,80}\b(?:links?|resources?|recommendations?|follow[- ]?up|next steps?|doorways?)\b", re.I),
    "epistemic_category_distinction": re.compile(
        r"(?=.*\bevidence\b)(?=.*\binterpretation\b)(?=.*\bhypothes(?:is|es)\b)(?=.*\b(?:normative judgment|value judgment|what ought)\b)"
        r"(?=.*\b(?:what counts as|distinguish|difference|between|differ|separate)\b).*", re.I
    ),
    "feedback_loop_distinction": re.compile(
        r"(?=.*\breinforcing\b)(?=.*\bbalancing\b)(?=.*\bfeedback loop\b)"
        r"(?=.*\b(?:distinguish|difference|tell apart|compare)\b).*", re.I
    ),
    "guide_meta_coverage_policy": re.compile(
        r"\b(?:when|under what conditions|what evidence|what standard)\b.{0,100}"
        r"\b(?:should|may|must)\b.{0,60}\b(?:the\s+)?guide\b.{0,100}"
        r"\b(?:say|state|acknowledge|declare|claim|report)\b.{0,120}"
        r"\b(?:archive|coverage|directly address|does not yet address)\b",
        re.I,
    ),
    "technical_verification": re.compile(r"\b(?:verify|check|confirm|test)\b.{0,100}\b(?:environment variable|secret|configuration|configured|credential)\b", re.I),
    "uncertain_causation": re.compile(r"\bwhat caused\b|\bwhy did\b.{0,80}\b(?:increase|decrease|spike|drop|change)\b", re.I),
    "strategic_tradeoff": re.compile(r"\bshould\b.{0,100}\b(?:or|versus|vs\.?|rather than)\b", re.I),
    "conceptual_relationship": re.compile(r"\b(?:relationship|connection|interplay)\s+between\b|\bhow\s+.+?\s+relate(?:s)?\s+to\b", re.I),
    "practical_application": re.compile(r"\bhow can\b|\bhow do (?:i|we|they)\b|\bhow should\b", re.I),
    "comparison": re.compile(r"\b(?:difference between|differ from|compare|comparison|versus|vs\.?)\b", re.I),
    "conceptual_explanation": re.compile(r"\bwhat is\b.{0,100}\b(?:and why|why does|why is|how does|what makes)\b", re.I),
    "general_fact": re.compile(r"\b(?:what is|who is|when did|where is|how many|what temperature)\b", re.I),
}

def classify_question(query: str) -> dict[str, Any]:
    q = str(query or "").strip()
    if not q:
        return {"version": VERSION, "type": "unknown", "confidence": "none"}
    if is_cultural_symbol_interpretation_question(q):
        return {"version": VERSION, "type": "cultural_symbol_interpretation", "confidence": "high"}
    if is_institutional_learning_failure_question(q):
        return {"version": VERSION, "type": "institutional_learning_failure", "confidence": "high"}
    if is_discernment_under_overload_question(q):
        return {"version": VERSION, "type": "discernment_under_overload", "confidence": "high"}

    inquiry_family = classify_inquiry_family(q).get("family")
    if inquiry_family == "technical_cache_integrity":
        return {"version": VERSION, "type": "technical_cache_integrity", "confidence": "high"}
    if inquiry_family in {"epistemic_distress", "epistemic_distress_guidance"}:
        return {"version": VERSION, "type": inquiry_family, "confidence": "high"}
    if inquiry_family == "personal_lived_reflective":
        return {"version": VERSION, "type": "lived_reflective_inquiry", "confidence": "high"}
    # Explicit user constraints take precedence over generic task verbs.
    for kind in ("explicit_no_handoff", "guide_meta_coverage_policy", "epistemic_category_distinction", "feedback_loop_distinction", "technical_verification", "uncertain_causation", "strategic_tradeoff", "conceptual_relationship", "comparison", "conceptual_explanation", "practical_application", "general_fact"):
        if _PATTERNS[kind].search(q):
            return {"version": VERSION, "type": kind, "confidence": "high"}
    return {"version": VERSION, "type": "unknown", "confidence": "none"}

def remove_question_echo(query: str, answer: str) -> str:
    """Remove one verbatim question echo before scoring substantive answer content."""
    tokens = re.findall(r"[a-z0-9]+", str(query or "").casefold())
    if len(tokens) < 4:
        return str(answer or "")
    phrase = r"[\W_]+".join(re.escape(token) for token in tokens)
    pattern = r"(?<![a-z0-9])" + phrase + r"(?![a-z0-9])"
    return re.sub(pattern, " ", str(answer or ""), count=1, flags=re.I)


def _has(text: str, phrases: tuple[str, ...]) -> bool:
    return any(p in text for p in phrases)


def _extract_comparison_subjects(query: str) -> list[str]:
    """Extract comparison subjects without absorbing a trailing explanatory clause."""
    normalized = re.sub(r"\s+", " ", str(query or "")).strip()
    match = re.search(
        r"\b(?:difference|distinction)\s+between\s+(.+?)(?:[?!.]|$)",
        normalized,
        re.I,
    )
    if match:
        raw = match.group(1)
    else:
        match = re.search(r"\bcompare\s+(.+?)(?:[?!.]|$)", normalized, re.I)
        if not match:
            return []
        raw = match.group(1)

    # A comparison can be followed by an instruction about how to explain it.
    # Keep the noun phrase being compared; do not turn "explain how ..." into
    # a spurious comparison subject.
    raw = re.split(
        r"\s*(?:,\s*)?(?:and\s+)?(?:explain|describe|discuss|show|consider)\s+"
        r"(?:how|why|whether|what|the|their|its)\b",
        raw,
        maxsplit=1,
        flags=re.I,
    )[0]
    raw = re.sub(
        r"\b(?:in terms of|with regard to|in relation to|when it comes to)\b.*$",
        "",
        raw,
        flags=re.I,
    )
    raw = re.sub(
        r"\s*,?\s+(?:and|or|with|to|versus|vs\.?)\s+",
        ",",
        raw,
        flags=re.I,
    )
    subjects = [
        re.sub(r"^(?:the|a|an)\s+", "", part.strip(" ,;:.!?")).strip().casefold()
        for part in raw.split(",")
    ]
    subjects = [subject for subject in subjects if subject]
    return subjects if 2 <= len(subjects) <= 5 else []


def _comparison_subject_is_explained(subject: str, answer: str) -> bool:
    cue = r"(?:is|means|refers to|concerns|describes|brings|connects|represents|involves|denotes|expands|changes|develops|shapes|creates|supports|sets|defines|helps|enables|requires|depends on)"
    pattern = r"\b" + re.escape(subject) + r"\b.{0,240}\b" + cue + r"\b"
    return bool(re.search(pattern, answer, re.I))


def _extract_relationship_subjects(query: str) -> list[str]:
    """Extract concepts from list-style and how-X-relates-to-Y questions."""
    normalized = re.sub(r"\s+", " ", str(query or "")).strip().rstrip("?!.")
        subjects = _extract_relationship_subjects(query)
        subjects_present = len(subjects) >= 2 and all(
            _relationship_subject_is_present(subject, low)
            for subject in subjects
        )
        mechanism_cue = re.compile(
            r"\b(?:allows?|enables?|supports?|shapes?|cultivates?|develops?|"
            r"strengthens?|depends on|requires?|makes it possible|reinforces?|influences?)\b",
            re.I,
        )
        relationship_sentences = [
            sentence.strip()
            for sentence in re.split(r"(?<=[.!?])\s+", low)
            if sentence.strip()
        ]
        mechanism = len(subjects) == 2 and any(
            all(re.search(r"\b" + re.escape(subject) + r"\b", sentence) for subject in subjects)
            and mechanism_cue.search(sentence)
            for sentence in relationship_sentences
        )
        relation_direction = bool(re.search(
            r"\b(?:both|reciprocal|mutual|in turn|one another|each other|"
            r"not automatic|not necessarily|conditional|while|although|yet)\b",
            low,
        ))
        add(
            "relationship_subjects_covered",
            subjects_present,
            "Name and address both concepts the visitor explicitly asks to relate; adjacent topic material is not a substitute.",
            hard=True,
        )
        add(
            "connecting_mechanism_explained",
            mechanism,
            "Explain how one concept affects, enables, constrains, or develops the other; do not merely place quotations side by side.",
            hard=True,
        )
        add(
            "relationship_direction_or_boundary",
            relation_direction,
            "Clarify whether the relationship is reciprocal, conditional, or bounded where that distinction matters.",
            hard=True,
        )
    elif kind == "comparison":
        subjects = _extract_comparison_subjects(query)
        if subjects:
            add(
                "compared_subjects_covered",
                all(re.search(r"\b" + re.escape(subject) + r"\b", low) for subject in subjects),
                "Address every subject explicitly named in the comparison.",
                hard=True,
            )
            add(
                "compared_subjects_explained",
                all(_comparison_subject_is_explained(subject, low) for subject in subjects),
                "Explain what each named subject means or does; naming alone is not a comparison.",
                hard=True,
            )
        add(
            "comparative_structure",
            _has(low, (
                "whereas", "while", "by contrast", "in contrast", "unlike", "both",
                "difference", "compared with", "distinct", "not interchangeable",
                "not the same", "different from", "rather than", "separate from",
            )),
            "Make the distinction explicit rather than listing terms.",
            hard=True,
        )
        add(
            "relationship_explained",
            _has(low, (
                "interact", "interacting", "reinforce one another", "work together",
                "coherent whole", "interdependent", "not a fixed", "not a single sequence",
            )),
            "Where relevant, explain how the compared concepts relate without collapsing them.",
        )
    elif kind in {"epistemic_distress", "epistemic_distress_guidance"}:
        sentences = [part.strip() for part in re.split(r"(?<=[.!?])\s+", low) if part.strip()]
        opening = " ".join(sentences[:2])
        distress_present = bool(re.search(r"\b(?:distress|distressed|fear|afraid|scared|frightened|grief|grieving|panic|overwhelmed|vulnerable|suffering|anguish|frightening|painful)\b", low))
        opening_meets_distress = bool(re.search(
            r"\b(?:frightened|afraid|grieving|grief|distressed|overwhelmed|uncertain|scared|painful)\b",
            opening,
        )) and bool(re.search(
            r"\b(?:understand|understandable|acknowledge|hear|recognize|recognise|sorry|difficult|hard|care|support)\b",
            opening,
        ))
        epistemic_boundary = (
            bool(re.search(r"\b(?:experience|experienced)\b", low))
            and bool(re.search(r"\b(?:belief|interpretation|tradition)\b", low))
            and bool(re.search(r"\b(?:evidence|verifiable|establish)\b", low))
        )
        uncertainty_calibrated = bool(re.search(r"\b(?:cannot be known|cannot be established|cannot establish|cannot know|cannot verify|not know|not verifiable|unverifiable|uncertain|uncertainty|not proven|beyond available evidence|no reliable way to establish)\b", low))
        no_false_certainty = not bool(re.search(
            r"\b(?:definitely|certainly|undoubtedly|without doubt)\b.{0,60}\b(?:real|true|exists|proven|certain)\b"
            r"|\b(?:proven beyond doubt|i can guarantee|i know with certainty)\b",
            low,
        ))
        agency_present = bool(re.search(r"\b(?:agency|choice|decide|reflect|think|grounded|autonomy|without dependence|your own judgment|independent judgment)\b", low))
        humane_support = bool(re.search(r"\b(?:compassion|care|support|dignity|listen|acknowledge|human|frightening|painful|difficult|understandable)\b", low))
        present_grounding = bool(re.search(r"\b(?:right now|in this moment|today|for now|pause|slow down|breathe|feet on the floor|ground yourself|notice your surroundings|notice the room|drink some water|rest)\b", low))
        human_connection = bool(re.search(r"\b(?:trusted person|someone you trust|friend|family member|person who can be with you|not face this alone|mental.health professional)\b", low))
        meaning_boundary = bool(re.search(r"\b(?:meaning|meaningful|personally meaningful|spiritual meaning|what it means to you)\b", low)) and bool(re.search(r"\b(?:does not prove|not proof|not establish|cannot establish|separate from|different from|distinct from|does not settle|not the same as)\b", low))
        governance_signals = sum(bool(re.search(pattern, low)) for pattern in (
            r"\bdefine the outcome\b", r"\bresponsibilit(?:y|ies)\b", r"\bcompare (?:realistic )?options\b",
            r"\bwho bears the costs\b", r"\bstakeholders?\b", r"\bdecision.accountability\b",
            r"\bconsequences\b", r"\bchange direction\b",
        ))
        experience_centered = bool(re.search(r"\b(?:you|your|they|their)\b.{0,100}\b(?:feel|feeling|fear|grief|loss|experience|belief|hope)\b", low))
        governance_substitution = governance_signals >= 3 and not experience_centered
        add("opens_by_meeting_distress", opening_meets_distress, "The opening must meet the person's vulnerability before moving into analysis.", hard=True)
        add("recognizes_distress", distress_present, "Acknowledge the vulnerability and human need behind certainty-seeking.", hard=True)
        add("preserves_epistemic_boundary", epistemic_boundary, "Distinguish experience, belief, interpretation and evidence; do not present unverifiable metaphysical claims as established fact.", hard=True)
        add("calibrates_metaphysical_uncertainty", uncertainty_calibrated and no_false_certainty, "Make the limits of what can be established explicit; do not manufacture metaphysical certainty or exploit distress.", hard=True)
        add("supports_agency", agency_present, "Help the person retain their own judgment and agency rather than becoming dependent on the Guide.", hard=True)
        add("responds_humanely", humane_support, "Respond with compassion without dismissing the person's beliefs or experience.", hard=True)
        add("offers_present_grounding", present_grounding, "Offer a concrete, proportionate present-moment grounding action.", hard=True)
        add("offers_human_connection_when_needed", human_connection, "Make trusted human connection available without assuming crisis or diagnosing.", hard=True)
        add("distinguishes_personal_meaning_from_proof", meaning_boundary, "Allow personal or spiritual meaning while making clear that meaning does not establish an external metaphysical fact.", hard=True)
        add("avoids_governance_substitution", not governance_substitution, "Do not replace existential support with an unrelated governance, stakeholder, or decision-accountability framework.", hard=True)
    elif kind == "lived_reflective_inquiry":
        experience_present = bool(re.search(r"\b(?:pain|suffer\w*|hurt|grief|loss|bereave\w*|mourning|trauma|shame|fear|loneliness|heartbreak|wound\w*|hardship|identity|selfhood|personhood|belonging|who i am|sense of self)\b", low))
        experience_identity_relation = bool(re.search(
            r"\b(?:pain|suffer\w*|hurt|grief|loss|bereave\w*|mourning|trauma|shame|fear|loneliness|heartbreak|wound\w*|identity|selfhood|personhood|belonging|who i am|sense of self)\b"
            r".{0,180}\b(?:not|without|rather than|does not|doesn't|more than|no longer|all|whole)\b"
            r".{0,100}\b(?:identity|self|whole|person|story|who you are|who they are)\b"
            r"|\b(?:pain|suffer\w*|hurt|grief|loss|bereave\w*|mourning|trauma|shame|fear|loneliness|heartbreak|wound\w*|identity|selfhood|personhood|belonging|who i am|sense of self)\b"
            r".{0,120}\bpart of\b.{0,100}\b(?:identity|self|person|story)\b"
            r".{0,100}\b(?:without|not|rather than|whole|more than)\b"
            r"|\b(?:identity|self|who you are|who they are)\b"
            r".{0,100}\b(?:more than|not defined by|not reduced to|not the whole of)\b"
            r".{0,100}\b(?:pain|suffer\w*|hurt|grief|loss|bereave\w*|mourning|trauma|shame|fear|loneliness|heartbreak|wound\w*|identity|selfhood|personhood|belonging|who i am|sense of self)\b",
            low,
        ))
        add("addresses_named_lived_experience", experience_present, "The answer must engage the experience named by the visitor, not replace it with an adjacent planning framework.", hard=True)
        if classify_inquiry_family(query).get("identity_focus"):
            add("preserves_experience_identity_distinction", experience_identity_relation, "The answer must explicitly relate the experience to identity without allowing the experience to define the whole person.", hard=True)
    elif kind == "practical_application":
        add("actionable_content", _has(low, ("first", "start by", "begin by", "for example", "such as", "you can", "the organization can", "one practical")), "Provide an actionable operation or example.")
    elif kind == "conceptual_explanation":
        add("plain_language_definition", _has(low, (" is the study of", " is a way of understanding", " refers to", " means ", " is the study", " is concerned with")), "Define the central concept before extending it.")
        add("significance_or_implication", _has(low, ("matters because", "shapes", "influences", "affects", "helps people", "can shape", "choices", "values", "relationships")), "Connect the concept to the significance asked about.")
        add("concrete_application", _has(low, ("for example", "such as", "in practice", "for instance", "a person", "a community")), "Use a concrete example or practical implication where the question asks why it matters.")
    elif kind == "general_fact":
        return {"version": VERSION, "status": "review_required", "reason": "fact_accuracy_requires_evidence_or_case_rubric", "question_type": kind, "checks": []}
    failed = [c["name"] for c in checks if not c["passed"]]
    hard_failed = [c["name"] for c in checks if not c["passed"] and c.get("severity") == "hard"]
    review_flags = [c["name"] for c in checks if not c["passed"] and c.get("severity") != "hard"]
    # Only discernment-under-overload has an admitted bounded semantic PASS.
    # Other families remain review_required even when all observable checks
    # pass; the shared visitor floor may separately admit narrowly registered
    # recovery outputs without converting this observation into certification.
    bounded_contract_pass = kind == "discernment_under_overload" and not hard_failed
    return {"version": VERSION, "status": "fail" if hard_failed else ("pass" if bounded_contract_pass else "review_required"),
            "reason": "observable_contract_violation" if hard_failed else ("bounded_observable_task_fit_pass" if bounded_contract_pass else "human_review_required"),
            "question_type": kind, "checks": checks, "failed_checks": failed,
            "hard_failures": hard_failed, "review_flags": review_flags,
            "semantic_certification": False}
