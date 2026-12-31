"""Layered answerability: answer general concepts without inventing authority.

This contract separates ordinary conceptual answerability from source-specific
authority. It does not certify facts, establish institutional doctrine, or
override higher-stakes verification and safety requirements.
"""
from __future__ import annotations

import re
from typing import Any

VERSION = "1.0"

_REALITY_IDEOLOGY = re.compile(
    r"\b(?:lead|leading|leadership)\b.{0,100}\b(?:from|grounded in|guided by)\b.{0,40}\breality\b"
    r".{0,70}\b(?:rather than|instead of|over|vs\.?|versus|not)\b.{0,50}\bideolog\w*\b"
    r"|\b(?:reality[- ]led|reality[- ]based)\b.{0,70}\b(?:ideolog\w*|doctrine)\b"
    r"|\b(?:ideolog\w*|doctrine)\b.{0,70}\b(?:reality[- ]led|reality[- ]based)\b",
    re.I,
)
# Conceptual questions are not limited to the singular "what is" form. In
# particular, "what are the limits/risks/boundaries of X?" is a normal
# explanatory request and must not bypass the shared answerability safeguard.
_MEANING_REQUEST = re.compile(
    r"\b(?:what does|what do|what is|what are|what were|what can|what should|"
    r"how is|how do|how does|how can|explain|describe|meaning of|"
    r"what would it mean|what is meant by)\b",
    re.I,
)

_CONCEPTUAL_SUBJECT = re.compile(
    r"\b(?:role|purpose|significance|importance|function|value|meaning|"
    r"relationship|contribution|impact|effect|nature|concept|principle|"
    r"limit\w*|boundar\w*|risk\w*|trade[- ]?off\w*|constraint\w*|"
    r"potential|assumption\w*|implication\w*|mechanism\w*|"
    r"model|framework|approach|theory|process|development|optimization|"
    r"optimisation|self[- ]improv\w*|self[- ]optim\w*)\b",
    re.I,
)

_GENERIC_EVIDENCE_LIMIT_REFUSAL = re.compile(
    r"(?:\b(?:i|we)\s+(?:cannot|can't|can not|am unable to)\b.{0,120}"
    r"(?:define|explain|establish|determine|answer|identify)|"
    r"\bnot enough (?:information|evidence|context)\b.{0,120}"
    r"(?:reliab|available|response|answer)|"
    r"\binformation available in this response alone\b|"
    r"\bcannot (?:reliably )?(?:define|explain|answer)\b)",
    re.I,
)

_SOURCE_SPECIFIC_OR_SOURCE_ONLY = re.compile(
    r"\b(?:according to|as defined by|official|formal|institution(?:al)?[- ]specific|"
    r"the archive(?:'s)? definition|in the living archive(?:'s)? (?:own )?(?:terms|usage|framework))\b"
    r"|\b(?:using|based on|drawn from)\b.{0,35}\b(?:only|solely|exclusively)\b.{0,30}\b(?:source|document|archive|text|publication)\b"
    r"|\b(?:only|solely|exclusively)\b.{0,35}\b(?:source|document|archive|text|publication)\b",
    re.I,
)
_HIGH_STAKES_CONTEXT = re.compile(
    r"\b(?:medical|clinical|healthcare|diagnos\w*|treatment plan|medication|legal|law|lawsuit|"
    r"investment|financial|tax|emergency|safety-critical|self[- ]harm)\b",
    re.I,
)

ARCHITECTURAL_CONTRACT = """LAYERED ANSWERABILITY — SHARED REASONING DISCIPLINE:
Do not treat the absence of an authoritative, source-specific definition as proof that a question is unanswerable. Separate answerability from authority. First determine what can responsibly be explained from established general knowledge and ordinary conceptual usage; distinguish that from interpretation or inference; and distinguish both from claims about what a particular institution formally teaches, defines, or endorses. Answer the answerable portion directly. Qualify interpretations in proportion to their support. Attribute institutional doctrine only when an available authoritative source supports that attribution. If source-specific authority is unavailable, state that limitation narrowly rather than withholding the general explanation. Abstain only from the portion that cannot responsibly be answered; do not manufacture certainty, and do not manufacture uncertainty to avoid useful reasoning. This discipline does not override safety, high-stakes professional boundaries, explicit source-only constraints, or the need to verify time-sensitive and specific factual claims."""

QUERY_CONTRACT = """QUERY-LEVEL REQUIREMENTS — EXPLAIN LEADING FROM REALITY RATHER THAN IDEOLOGY:
Answer the general conceptual question directly; do not require a formal Living Archive definition before explaining ordinary meaning. Explain that leading from reality begins with actual conditions, observable evidence, constraints, and the lived experience of affected people, and allows understanding and action to be revised when evidence warrants it. Contrast this with allowing a fixed set of beliefs, doctrine, or a predetermined preferred outcome to dictate which facts are noticed, how contrary evidence is interpreted, or what conclusions are permitted. Preserve the important boundary: reality-led leadership is not value-free or principle-free; values can guide what matters, while evidence and consequences test whether one's understanding and chosen means fit the world as it is. Give one concrete practical example. Clearly label this as a general conceptual explanation, not a formal Living Archive definition, unless a retrieved authoritative Archive source establishes such a definition. Do not claim that all ideology is inherently false or harmful."""

def is_reality_vs_ideology_leadership_question(query: str) -> bool:
    """Recognize the bounded conceptual contrast and common paraphrases."""
    q = re.sub(r"\s+", " ", str(query or "")).strip()
    return bool(
        q
        and _REALITY_IDEOLOGY.search(q)
        and _MEANING_REQUEST.search(q)
        and not _SOURCE_SPECIFIC_OR_SOURCE_ONLY.search(q)
        and not _HIGH_STAKES_CONTEXT.search(q)
    )

_INTERDISCIPLINARY_DOMAIN_SELECTION = re.compile(
    r"\b(?:primary domain|main domain|principal domain)\b.{0,100}\b(?:secondary|related|connected|supporting)\s+(?:domains?|connections?|disciplines?)\b"
    r"|\b(?:secondary|related|connected)\s+(?:domains?|connections?|disciplines?)\b.{0,100}\b(?:primary|main|principal)\s+domain\b",
    re.I,
)
_INTERDISCIPLINARY_DOMAIN_TERMS = re.compile(
    r"\b(?:psycholog\w*|ethic\w*|governance|politic\w*|econom\w*|sociolog\w*|ecolog\w*|legal|law|culture|history|technology|education|philosoph\w*|medicine|health)\b",
    re.I,
)
_INTERDISCIPLINARY_DOMAIN_SELECTION_INSTRUCTION = """INTERDISCIPLINARY DOMAIN OWNERSHIP — PRIMARY DOMAIN AND SECONDARY CONNECTIONS:
Classify a question by its central object of inquiry and the judgment or outcome it asks for, not by counting disciplinary keywords. Identify what is being explained, decided, evaluated, or changed; what evidence and reasoning would answer that task; and where the consequential intervention, responsibility, or decision lies. The primary domain is the discipline whose concepts and methods do the most explanatory or evaluative work for the requested answer. Treat other domains as secondary connections only when they materially explain causes, constrain choices, establish obligations, or illuminate consequences. Use a removal test: if omitting a domain would make the answer materially incomplete or misleading, retain it as a connection. Do not force a single-domain label when two or more disciplines are genuinely co-central; describe the inquiry as interdisciplinary and state the shared question. Distinguish descriptive psychological claims about behavior and mental processes, normative ethical claims about duties and values, and governance claims about collective authority, rules, institutions, and accountability. A topic word alone does not establish domain ownership."""

def is_interdisciplinary_domain_selection_question(query: str) -> bool:
    """Recognize explicit requests for primary-domain and secondary-connection criteria."""
    q = re.sub(r"\s+", " ", str(query or "")).strip()
    return bool(
        q
        and _INTERDISCIPLINARY_DOMAIN_SELECTION.search(q)
        and _INTERDISCIPLINARY_DOMAIN_TERMS.search(q)
        and re.search(r"\b(?:what|which|how|criteria|signals|determin\w*|identify|classif\w*)\b", q, re.I)
        and not _SOURCE_SPECIFIC_OR_SOURCE_ONLY.search(q)
    )

def interdisciplinary_domain_selection_recovery() -> str:
    """Explain domain ownership without flattening an interdisciplinary question."""
    return (
        "The primary domain should be determined by the question's central object and the kind of answer it requires—not by which discipline contributes the most keywords. First ask what the question is trying to understand, decide, evaluate, or change. Then identify which discipline supplies the main concepts, evidence, and reasoning needed to answer that task. That discipline owns the primary domain.\n\n"
        "Psychology is primary when the central issue is how people perceive, feel, learn, decide, or behave. Ethics is primary when the central issue is what is right, fair, permissible, or owed—and why. Governance is primary when the central issue is how collective decisions are authorized, rules are made and applied, institutions are held accountable, or shared responsibilities are allocated. These domains can explain one another, but they ask different kinds of questions: what happens, what ought to happen, and who has authority and responsibility to decide or act.\n\n"
        "Use three practical tests for secondary connections. **The explanation test:** does another domain explain a cause or mechanism the primary domain cannot explain alone? **The consequence test:** does it reveal who is affected, what obligations arise, or what institutional effects follow? **The removal test:** if that connection were omitted, would the answer become materially incomplete or misleading? Retain it when the answer to one of these tests is yes; otherwise mention it only if it genuinely helps orientation.\n\n"
        "For example, a question about why people comply with a rule may be primarily psychological, with governance explaining the rule and ethics evaluating its legitimacy. A question about whether a rule is fair may be primarily ethical, with psychology explaining its effects and governance explaining how it is enacted. A question about who should make and enforce the rule is primarily about governance, with ethics setting legitimacy constraints and psychology informing likely human responses. If two domains have equal explanatory or decision-making weight, call it interdisciplinary rather than inventing a hierarchy. The guiding principle is: primary domain by the work needed to answer; secondary connections by material contribution to understanding, judgment, or consequence."
    )

def build_answerability_plan(query: str) -> dict[str, Any] | None:
    """Return architectural and query-level guidance for answerable conceptual tasks."""
    if is_interdisciplinary_domain_selection_question(query):
        return {
            "version": VERSION,
            "task_class": "interdisciplinary_domain_selection",
            "architectural_contract": ARCHITECTURAL_CONTRACT,
            "composition_instruction": _INTERDISCIPLINARY_DOMAIN_SELECTION_INSTRUCTION,
            "required_dimensions": [
                "central_object_and_requested_deliverable",
                "primary_domain_by_explanatory_or_evaluative_work",
                "psychology_ethics_governance_distinction",
                "secondary_connections_by_material_contribution",
                "removal_test_for_secondary_connections",
                "explicit_interdisciplinary_status_when_co_central",
            ],
        }
    if not is_reality_vs_ideology_leadership_question(query):
        return None
    return {
        "version": VERSION,
        "task_class": "reality_vs_ideology_leadership",
        "architectural_contract": ARCHITECTURAL_CONTRACT,
        "composition_instruction": QUERY_CONTRACT,
        "required_dimensions": [
            "actual_conditions_and_evidence",
            "fixed_belief_or_preferred_outcome_contrast",
            "values_are_not_excluded",
            "revision_in_response_to_evidence",
            "general_meaning_distinguished_from_institutional_doctrine",
        ],
    }

def reality_vs_ideology_recovery() -> str:
    """Provide a bounded, source-independent explanation of the concept."""
    return (
        "To lead from reality rather than ideology is to let actual conditions, evidence, "
        "constraints, and people's lived experience shape how you understand a situation and what you do. "
        "Ideology becomes the driver when a fixed set of beliefs or a preferred outcome decides in advance "
        "which facts count, which evidence is noticed, and which conclusions are allowed.\n\n"
        "This does not mean leading without values or principles. Values can guide what matters; reality tests "
        "whether our understanding and chosen means fit the world as it is. A reality-led leader states "
        "assumptions, listens to people affected, looks for evidence that could challenge the current view, "
        "and changes course when the facts warrant it. Ideological rigidity instead protects the doctrine "
        "by dismissing or explaining away contrary evidence.\n\n"
        "For example, if a policy intended to improve public services is not helping the people it was designed "
        "for, reality-led leadership examines the results, listens to those affected, and revises the policy. "
        "Ideological rigidity insists the policy must be working and discounts the evidence. This is a general "
        "conceptual explanation, not a claim about a formal Living Archive definition."
    )

def has_reality_vs_ideology_explanation(response: str) -> bool:
    """Require the central contrast, value boundary, and evidence-responsive action."""
    text = re.sub(r"\s+", " ", str(response or "")).casefold()
    return bool(
        re.search(r"\breality\b.{0,220}\b(?:evidence|actual conditions|observable conditions)\b", text)
        and re.search(r"\bideolog\w*\b.{0,240}\b(?:belief|doctrine|preferred outcome|predetermined)\b", text)
        and re.search(r"\b(?:values|principles)\b.{0,180}\b(?:reality|evidence|conditions|guide)\b", text)
        and re.search(r"\b(?:change|revise|adapt|correct)\w*\b.{0,180}\b(?:evidence|facts|conditions)\b|\b(?:evidence|facts|conditions)\b.{0,180}\b(?:change|revise|adapt|correct)\w*\b", text)
        and re.search(r"\b(?:for example|imagine|suppose|in practice)\b", text)
    )


_INTERDISCIPLINARY_META_DEFLECTION = re.compile(
    r"^\s*(?:your question (?:does not|doesn't) name a specific topic|"
    r"no primary domain can be determined from (?:the )?wording alone|"
    r"the question does not specify a topic|"
    r"without a specific topic,? (?:i|we) cannot determine the primary domain)",
    re.I,
)


def has_interdisciplinary_domain_selection_explanation(response: str) -> bool:
    """Require substantive reasoning and a direct opening, not a meta-level deflection."""
    raw = str(response or "").strip()
    text = re.sub(r"\s+", " ", raw).casefold()
    if _INTERDISCIPLINARY_META_DEFLECTION.search(raw):
        return False
    return bool(
        all(term in text for term in ("psychology", "ethics", "governance"))
        and "primary domain" in text
        and "secondary connections" in text
        and "central object" in text
        and "removal test" in text
        and ("interdisciplinary" in text or "co-central" in text or "equally central" in text)
    )


def is_unjustified_conceptual_abstention(query: str, response: str) -> bool:
    """Detect a generic evidence-limit refusal to an ordinary conceptual question.

    This is a response-quality signal, not a claim that every concept is
    answerable. Source-only requests and high-stakes questions are excluded.
    The caller gets one bounded provider repair attempt; this function never
    manufactures subject-matter content.
    """
    q = re.sub(r"\s+", " ", str(query or "")).strip()
    answer = re.sub(r"\s+", " ", str(response or "")).strip()
    if not q or len(answer) < 20:
        return False
    if _SOURCE_SPECIFIC_OR_SOURCE_ONLY.search(q) or _HIGH_STAKES_CONTEXT.search(q):
        return False
    if not _MEANING_REQUEST.search(q):
        return False
    if not _CONCEPTUAL_SUBJECT.search(q):
        return False
    return bool(_GENERIC_EVIDENCE_LIMIT_REFUSAL.search(answer))

def enforce_answerability_payload(query: str, payload: Any) -> Any:
    """Enforce layered answerability at the final visitor boundary.

    This catches generic evidence-limit refusals regardless of whether the
    candidate came from a provider, deterministic recovery, a cache, or a
    delegated path. It answers only the bounded conceptual portion and never
    manufactures Archive-specific authority.
    """
    if not isinstance(payload, dict):
        return payload
    response = str(payload.get("response") or payload.get("answer") or "")
    interdisciplinary_task = is_interdisciplinary_domain_selection_question(query)
    interdisciplinary_failure = (
        interdisciplinary_task
        and not has_interdisciplinary_domain_selection_explanation(response)
    )
    generic_failure = is_unjustified_conceptual_abstention(query, response)
    if not interdisciplinary_failure and not generic_failure:
        return payload

    try:
        if interdisciplinary_failure:
            recovered = interdisciplinary_domain_selection_recovery()
        else:
            # Lazy import avoids coupling the classifier to the recovery catalogue
            # during module initialization.
            from deterministic_answer_recovery import compose_recovery
            recovered = str(compose_recovery(query) or "").strip()
    except Exception:
        return payload
    if not recovered or (
        interdisciplinary_failure
        and not has_interdisciplinary_domain_selection_explanation(recovered)
    ) or (
        generic_failure
        and is_unjustified_conceptual_abstention(query, recovered)
    ):
        return payload

    corrected = dict(payload)
    corrected["response"] = recovered
    if "answer" in corrected:
        corrected["answer"] = recovered
    corrected["response_shape"] = "explanatory"
    corrected["answer_basis"] = {
        "kind": "general_knowledge",
        "label": "General knowledge",
        "explanation": (
            "A bounded general-knowledge explanation, distinct from any "
            "formal Living Archive definition or endorsement."
        ),
    }
    # Answer recovery and navigation are independent contracts. Clear any
    # stale provider-supplied destination, but do not convert an answerability
    # repair into a terminal no-doorway decision. The shared final doorway
    # boundary must independently evaluate verified canonical continuations.
    corrected["recommendation"] = None
    corrected["canonical_doorway"] = None
    corrected["doorway"] = None
    corrected["authoritative_doorway"] = None
    corrected["continue_exploring"] = None
    corrected["continuation_resource"] = None
    corrected["follow_up_resource"] = None
    corrected["doorway_title"] = ""
    corrected["doorway_url"] = ""
    corrected["doorway_decision"] = "not_evaluated"
    corrected["doorway_selection_status"] = "NOT_EVALUATED"
    corrected["doorway_selection_evaluated"] = False
    corrected["doorway_selection_source"] = "layered_answerability_recovery_pending_shared_selection"
    corrected["doorway_omission_reason"] = (
        "Answerability recovery does not determine navigation. The shared final "
        "doorway boundary must independently evaluate verified canonical continuations."
    )
    corrected.pop("navigation_suppressed_by_task_contract", None)
    corrected["processing"] = (
        "final_visitor_boundary_interdisciplinary_domain_recovery"
        if interdisciplinary_failure
        else "final_visitor_boundary_layered_answerability_recovery"
    )
    corrected["route_source"] = "guide_final_visitor_boundary"
    return corrected

