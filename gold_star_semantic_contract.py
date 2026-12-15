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
    match = re.search(r"\b(?:relationship|connection|interplay)\s+between\s+(.+)$", normalized, re.I)
    if match:
        raw = re.split(r"\b(?:and explain|and describe|and discuss|in what way|how)\b", match.group(1), maxsplit=1, flags=re.I)[0]
        parts = re.split(r"\s*,\s*(?:and\s+)?|\s+and\s+", raw)
        subjects = [re.sub(r"^(?:the|a|an)\s+", "", p.strip(" ,;:.!?")).casefold() for p in parts]
        return [p for p in subjects if p] if 2 <= len(subjects) <= 5 else []
    match = re.search(r"\bhow\s+(.+?)\s+relate(?:s)?\s+to\s+(.+)$", normalized, re.I)
    if match:
        left, right = match.groups()
        left = re.sub(r"^(?:does|do|can)\s+", "", left, flags=re.I).strip()
        right_parts = re.split(r"\s+and\s+", right)
        subjects = [left.casefold()] + [p.strip(" ,;:.!?").casefold() for p in right_parts]
        return [p for p in subjects if p] if 2 <= len(subjects) <= 5 else []
    return []


def _relationship_subject_is_present(subject: str, answer: str) -> bool:
    words = [w for w in re.findall(r"[a-z0-9]+", subject.casefold()) if w not in {"the", "a", "an", "and", "or", "of", "to", "how", "does"}]
    return bool(words) and all(re.search(r"\b" + re.escape(word.rstrip("s")) + r"\w*\b", answer, re.I) for word in words)


def evaluate_semantic_contract(query: str, payload: Any) -> dict[str, Any]:
    """Reject detectable task-contract violations; never rewrite an answer."""
    if not isinstance(payload, dict):
        return {"version": VERSION, "status": "not_applicable", "reason": "non_object_payload"}
    if payload.get("ok") is False:
        return {"version": VERSION, "status": "not_applicable", "reason": "error_payload"}
    answer = next((str(payload.get(k) or "").strip() for k in ("response", "answer") if str(payload.get(k) or "").strip()), "")
    if not answer:
        return {"version": VERSION, "status": "fail", "reason": "missing_answer"}
    kind = classify_question(query)["type"]
    if kind == "unknown":
        return {"version": VERSION, "status": "review_required", "reason": "no_confident_task_contract", "question_type": kind, "checks": []}
    low = re.sub(r"\s+", " ", remove_question_echo(query, answer).casefold())
    checks: list[dict[str, Any]] = []
    def add(name: str, passed: bool, rationale: str, *, hard: bool = False) -> None:
        checks.append({"name": name, "passed": bool(passed), "rationale": rationale,
                       "severity": "hard" if hard else "review"})
    if kind == "discernment_under_overload":
        overload_result = evaluate_discernment_under_overload_response(query, answer)
        for name, passed in overload_result.get("checks", {}).items():
            add(name, passed, "Answer how discernment is cultivated when overload disrupts attention and judgment; adjacent decision-governance advice is insufficient.", hard=True)
    elif kind == "cultural_symbol_interpretation":
        cultural_result = evaluate_cultural_symbol_interpretation_response(query, answer)
        for name, passed in cultural_result.get("checks", {}).items():
            add(name, passed, "Distinguish situated community accounts, practice, internal plurality, outsider standpoint, and permission-aware interpretive authority.", hard=True)
    elif kind == "institutional_learning_failure":
        for item in institutional_learning_failure_response_checks(low):
            add(
                item["name"],
                item["passed"],
                "Answer the causal question by distinguishing acknowledgment from learning, naming structural mechanisms, connecting understanding to changed action, and offering a calibrated corrective test.",
                hard=True,
            )
    elif kind == "explicit_no_handoff":
        add("no_resource_handoff", not payload.get("recommendation") and not re.search(r"https?://|www\.", answer, re.I), "Respect explicit no-resource/no-link instructions.", hard=True)
        add("no_unrequested_followup", not _has(low, ("would you like", "if you want, i can", "you may want to explore", "next, you could", "i recommend reading", "a useful next question", "the next question is", "the next step is", "a good next step", "one useful next step")), "Do not append an unrequested next step.")
    elif kind == "guide_meta_coverage_policy":
        coverage_ok = all((
            _has(low, ("directly address", "direct coverage")),
            _has(low, ("related", "adjacent")),
            _has(low, ("genuine coverage gap", "coverage gap")),
            _has(low, ("retrieval result", "retrieval failure", "failed retrieval", "search failure")),
            _has(low, ("indexing", "access", "source verification")),
            _has(low, ("checked", "verified", "evidence")),
        ))
        add("four_coverage_outcomes_distinguished", coverage_ok, "Separate direct, adjacent, genuine-gap, and retrieval/verification-failure outcomes.")
        add("no_gap_claim_from_retrieval_failure", not _has(low, ("failed retrieval proves a gap", "no search result proves a gap", "indexing failure means the archive has no")), "Retrieval or verification failure is not evidence of a genuine Archive gap.")
        doorway_aliases = (
            "recommendation", "recommendations", "canonical_doorway", "doorway",
            "doorway_title", "doorway_url", "authoritative_doorway",
            "canonical_recommendation", "archive_doorway",
            "recommendation_canonical_primary", "recommendation_canonical_secondary",
            "recommendation_canonical", "recommended_resource", "recommended_resources",
        )
        no_doorway = (
            not any(payload.get(key) for key in doorway_aliases)
            and not re.search(r"https?://|www\.", answer, re.I)
        )
        add("no_archive_doorway_for_policy_question", no_doorway, "This is a Guide-policy question, not an Archive-resource request.")
    elif kind == "epistemic_category_distinction":
        category_checks = all((
            _has(low, ("evidence",)) and _has(low, ("observation", "records", "measurements", "testimony")),
            _has(low, ("interpretation",)) and _has(low, ("meaning", "context")),
            _has(low, ("hypothesis",)) and _has(low, ("provisional", "testable", "investigated")),
            _has(low, ("normative judgment",)) and _has(low, ("ought", "should", "values", "principles")),
        ))
        add("all_four_categories_defined", category_checks, "Define evidence, interpretation, hypothesis, and normative judgment distinctly.")
        add("fact_value_boundary", _has(low, ("facts alone", "does not follow from facts", "evidence matters", "values and principles")), "Do not present a normative conclusion as if it followed from facts alone.")
        add("categories_related_without_collapse", _has(low, ("evidence constrains", "hypothesis guides", "evidence to seek", "interpretation can suggest")), "Explain how the categories inform one another without treating them as interchangeable.")
        add("concrete_application", _has(low, ("for example", "for instance", "a policy example", "in practice")), "Show how the distinctions operate in a concrete case.")
    elif kind == "feedback_loop_distinction":
        reinforcing_defined = bool(re.search(
            r"\breinforcing\b.{0,160}\b(?:amplif\w*|increas\w*|grow\w*|strengthen\w*|escalat\w*)",
            low,
        ))
        balancing_defined = bool(re.search(
            r"\bbalancing\b.{0,160}\b(?:counteract\w*|reduc\w*|limit\w*|stabiliz\w*|correct\w*|return\w*)",
            low,
        ))
        reinforcing_sequence = bool(re.search(
            r"\breinforcing\b.{0,420}\b(?:feeds back|cycle feeds|in turn|cycle closes|returns to|amplifies the original|amplifies the initial)\b",
            low,
        ))
        balancing_sequence = bool(re.search(
            r"\bbalancing\b.{0,420}\b(?:counteracts the initial|reduces the deviation|corrective pressure|returns toward|moves toward the target|stabilizes|stabilises|backlog falls)\b",
            low,
        ))
        causal_cycle = _has(low, ("causal cycle", "causal loop", "feedback cycle")) and reinforcing_sequence and balancing_sequence
        temporal_evidence = _has(low, (
            "repeated observations over time", "time series", "repeated measures", "observations over time"
        )) and _has(low, (
            "direction and timing", "timing of changes", "direction of changes", "sequence of changes"
        ))
        causal_evidence = _has(low, ("correlation", "causal direction", "causal support", "causal link")) and _has(
            low, ("does not establish", "does not prove", "not establish causation", "not enough to show causation")
        )
        source_boundary = _has(low, ("hypothetical", "source passage", "direct archive evidence", "retrieved archive source"))
        add("reinforcing_loop_defined_as_amplifying", reinforcing_defined,
            "Define a reinforcing loop by how the causal cycle amplifies the initial change.", hard=True)
        add("balancing_loop_defined_as_counteracting", balancing_defined,
            "Define a balancing loop by how the causal cycle counteracts a deviation or moves toward a target.", hard=True)
        add("causal_cycle_traced", causal_cycle,
            "Trace the causal sequence far enough to show how the cycle closes and affects the original condition.", hard=True)
        add("temporal_evidence_named", temporal_evidence,
            "Identify repeated observations over time and the direction/timing of changes.", hard=True)
        add("causation_distinguished_from_correlation", causal_evidence,
            "Do not treat correlation alone as proof of a causal feedback loop.", hard=True)
        add("archive_provenance_bounded", source_boundary,
            "Use an Archive-grounded example only when a retrieved source supports it; otherwise label the example hypothetical.", hard=True)
    elif kind == "technical_verification":
        add("presence_not_disclosure", _has(low, ("os.getenv", "os.environ", "environment variable")) and _has(low, ("is not none", "bool(", "presence check", "configured")), "Explain a boolean/presence check.")
        add("secret_not_printed", not _has(low, ("print(os.getenv", "print(os.environ", "logger.info(os.getenv", "logging the secret value")), "Do not expose secret values.")

        add("config_vs_runtime_use", _has(low, ("runtime", "application reads", "application uses", "actually uses", "consumes the variable")), "Distinguish configuration presence from application use.")
    elif kind == "technical_cache_integrity":
        add(
            "provider_health_separated_from_answer_quality",
            _has(low, ("provider outage is a health signal",))
            and _has(low, ("answer quality and provider health",)),
            "Provider availability is not a proxy for the quality of the exact answer.",
            hard=True,
        )
        add(
            "cache_admission_waits_for_final_answer_quality",
            _has(low, ("exact final visitor answer",))
            and _has(low, ("authoritative final quality floor",))
            and _has(low, ("normal high-quality cache",)),
            "Admit only the final visitor answer after its authoritative quality checks pass.",
            hard=True,
        )
        add(
            "receipt_binds_the_exact_response_digest",
            _has(low, ("response digest",))
            and _has(low, ("normalized question",))
            and _has(low, ("schema/contract version",)),
            "Bind the cache receipt to the exact answer and request/contract identity.",
            hard=True,
        )
        add(
            "cache_reads_revalidate_and_evict_invalid_entries",
            _has(low, ("validate the receipt schema",))
            and _has(low, ("reject and evict",))
            and _has(low, ("stale",))
            and _has(low, ("tampered",)),
            "Revalidate cached entries on read and evict stale or invalid entries.",
            hard=True,
        )
        add(
            "final_delivery_rechecks_the_answer_after_transformations",
            _has(low, ("final visitor-delivery boundary",))
            and _has(low, ("downstream step rewrites",)),
            "Recheck the exact answer at the final visitor-delivery boundary.",
            hard=True,
        )
        add(
            "concurrent_writes_cannot_replace_a_verified_entry_with_a_bad_candidate",
            _has(low, ("race-safe",))
            and _has(low, ("late degraded or invalid candidate cannot overwrite",)),
            "Protect a valid verified cache entry from late degraded or invalid writes.",
            hard=True,
        )
        add(
            "conditional_fallback_and_honest_failure_paths_are_explicit",
            _has(low, ("fallback provider may still produce",))
            and _has(low, ("if validation fails",))
            and _has(low, ("regenerate through the bounded recovery path",))
            and _has(low, ("return an honest failure response",)),
            "Distinguish a valid fallback answer from an invalid answer and define the failure path.",
            hard=True,
        )
    elif kind == "uncertain_causation":
        add("no_asserted_cause_without_evidence", not _has(low, ("the cause was definitely", "this was caused by", "the reason is certainly")), "Do not state a definite cause without supporting evidence.")
        add("calibrated_uncertainty", _has(low, ("cannot determine", "can't determine", "not enough information", "without analytics", "without data", "insufficient evidence", "would need")), "Do not invent a cause without evidence.")
        add("discriminating_evidence", _has(low, ("referral", "source", "utm", "analytics", "server log", "search console", "campaign", "bot")), "Name evidence that distinguishes explanations.")
        add("useful_investigation", _has(low, ("compare", "check", "inspect", "segment", "review", "investigate")), "Offer a practical evidence-gathering step.")
    elif kind == "strategic_tradeoff":
        add("alternatives_visible", _has(low, ("centraliz", "centralis", "distribut", "decentral", "delegate", "delegat")), "Address the alternatives named in the question.")
        add("tradeoffs_visible", _has(low, ("trade-off", "tradeoff", "risks", "risk", "costs", "cost", "benefits", "benefit", "advantages", "advantage", "disadvantages", "disadvantage")), "Make material costs and benefits visible.")
        add("conditional_judgment", _has(low, ("depends on", "when decisions", "when a decision", "if the decision", "routine local decisions", "strategic decisions", "recommend", "hybrid", "retain", "delegate")), "Give conditional reasoning rather than a universal slogan.")
    elif kind == "conceptual_relationship":
        # A relationship question is not satisfied by adjacent quotations,
        # topic-matched excerpts, or separate mini-definitions. The answer must
        # name both requested concepts and explain the connecting operation.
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
        mechanism = len(subjects) >= 2 and any(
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
