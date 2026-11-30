"""Question-scoped contract for revisability with constitutional boundedness.

This operational response method does not invent or amend constitutional
source texts. It distinguishes protected invariants from revisable knowledge,
interpretation, and provisional experiments.
"""
import re
from typing import Any, Dict

_VERSION = "1.1.0"

def is_archive_revisability_boundedness_question(question: str) -> bool:
    q = str(question or "")
    archive = bool(re.search(r"\b(?:the\s+)?archive\b", q, re.I))
    revisable = bool(re.search(r"\b(?:revis(?:able|ion|e)|updat(?:e|ing)|evolv(?:e|ing))\b", q, re.I))
    bounded = bool(re.search(r"\b(?:unbounded|unboundedness|boundaries|bounded|conceptual\s+sprawl)\b", q, re.I))
    return archive and revisable and bounded

def evaluate_archive_revisability_boundedness_response(question: str, response: str) -> Dict[str, Any]:
    applies = is_archive_revisability_boundedness_question(question)
    if not applies:
        return {"version": _VERSION, "applies": False, "passed": True, "missing": []}
    text = str(response or "")
    checks = {
        "states_protected_invariants": bool(re.search(r"\b(?:constitutional\s+invariants|protected\s+invariants|non-negotiable\s+invariants)\b", text, re.I))
            and bool(re.search(r"\b(?:purpose|identity|authority|source)\b", text, re.I)),
        "separates_knowledge_statuses": all(bool(re.search(p, text, re.I)) for p in (
            r"\bcanonical\s+knowledge\b", r"\binterpretive\s+development\b", r"\bexperimental\s+knowledge\b"
        )),
        "defines_revision_authority": bool(re.search(r"\b(?:authorized\s+review|designated\s+review\s+authority|governed\s+review)\b", text, re.I))
            and bool(re.search(r"\b(?:approve|approval|authorize|authorization)\b", text, re.I)),
        "requires_traceable_revision_record": all(bool(re.search(p, text, re.I)) for p in (
            r"\b(?:version|versioned)\b", r"\b(?:provenance|source)\b", r"\b(?:rationale|reason)\b", r"\b(?:dissent|unresolved)\b"
        )),
        "provides_boundary_test": bool(re.search(r"\b(?:boundary test|boundedness test|admission test)\b", text, re.I))
            and bool(re.search(r"\b(?:scope|evidence|operational consequence|duplicate)\b", text, re.I)),
        "distinguishes_proposal_from_canonical_change": bool(re.search(r"\bprovisional\b", text, re.I))
            and bool(re.search(r"\b(?:validation|validated)\b", text, re.I))
            and bool(re.search(r"\b(?:not yet canonical|does not become canonical|not canonical until)\b", text, re.I)),
        "preserves_revision_history": bool(re.search(r"\b(?:superseded|revision history|prior versions)\b", text, re.I))
            and bool(re.search(r"\b(?:reversible|revisit|reconsider)\b", text, re.I)),
        "answers_the_unboundedness_risk": bool(re.search(r"\b(?:conceptual sprawl|unbounded expansion|unboundedness)\b", text, re.I))
            and bool(re.search(r"\b(?:reject|defer|exclude)\b", text, re.I)),
        "relevant_continuation": bool(re.search(r"\b(?:meaning|certainty|uncertainty|discernment)\b", text, re.I))
            and bool(re.search(r"\b(?:spiritual|existential|narrative|interpretation)\b", text, re.I)),
        # Navigation belongs in the Guide's separate doorway component, never
        # as a raw URL, Markdown link, or HTML anchor inside visitor prose.
        "doorway_separated_from_answer": not bool(re.search(
            r"(?:https?://\S+|\[[^\]]+\]\(https?://[^)]+\)|<a\b)",
            text,
            re.I,
        )),
    }
    missing = [name for name, passed in checks.items() if not passed]
    return {"version": _VERSION, "applies": True, "passed": not missing, "missing": missing}

def build_archive_revisability_boundedness_recovery() -> str:
    return (
        "The Archive can remain revisable without becoming conceptually unbounded by separating what gives it constitutional identity "
        "from what it learns, interprets, and tests. Revisability must operate inside a defined constitutional frame; it must not turn "
        "every new idea into a new principle or allow accumulated interpretations to silently rewrite the source.\n\n"
        "First, protect the constitutional invariants: the Archive's purpose, identity, governing commitments, and the authority and "
        "provenance of its source texts. Ordinary editorial revision may clarify or translate these commitments, but it cannot amend "
        "them by implication. A change to an invariant requires the distinct, formally authorized constitutional process—not an ordinary "
        "content update. The invariant is the boundary; it is not a claim that every current explanation is permanent.\n\n"
        "Second, label the status of what the Archive contains. Canonical knowledge is what has been established through the Archive's "
        "recognized source and validation process. Interpretive development is a reasoned explanation or synthesis that remains answerable "
        "to its sources and may be refined. Experimental knowledge is a proposal or practice being tested; it remains provisional and "
        "does not become canonical until validation and the appropriate approval are recorded. These categories prevent a useful new "
        "interpretation from being mistaken for a constitutional change, or an experiment from being presented as settled knowledge.\n\n"
        "Third, make revision a governed transaction rather than an open-ended invitation. A proposal should identify the exact claim or "
        "entry affected, its current status, the source and provenance, the reason for change, the concepts and practices affected, the "
        "expected operational consequence, and any unresolved objection or dissent. A designated review authority checks the proposal "
        "against the invariants and the evidence, then records approval, rejection, or deferral. The record is versioned: retain prior "
        "versions, the decision and rationale, the date and authority, and links to the supporting sources. Superseded material remains "
        "traceable rather than silently disappearing.\n\n"
        "Fourth, apply a boundary test before admitting a new concept or expanding an existing one. Does it clarify a real distinction or "
        "solve a demonstrated gap? Is its meaning and scope precise? Is it supported by identifiable evidence or explicitly marked as "
        "interpretation or experiment? Does it connect coherently to the existing architecture without duplicating an established concept? "
        "Does it produce a discernible operational consequence? If it cannot pass these tests, reject or defer it. Novelty, resonance, or "
        "the possibility of future usefulness is not sufficient reason for canonical inclusion.\n\n"
        "This creates two different speeds of change: learning and interpretation can develop continuously, while canonical recognition "
        "and constitutional amendment move through slower, explicit review. Revisions remain reversible and can be revisited when evidence changes, but the "
        "revision history remains visible and the authority for each change remains clear. That is how the Archive stays alive without "
        "allowing conceptual sprawl or mistaking expansion for progress: it can learn broadly, while changing its foundations only through the authority and process "
        "appropriate to that level of change.\n\n"
        "The same discipline matters wherever a search for meaning risks becoming a demand for certainty. Discernment keeps "
        "interpretation open to evidence and correction without dismissing meaning or allowing a compelling spiritual or existential "
        "narrative to become canonical prematurely. The related resource is presented separately through the Guide's standard "
        "Continue Exploring doorway, rather than embedded as a hyperlink in the answer."
    )

def build_archive_revisability_boundedness_instruction(question: str) -> str:
    if not is_archive_revisability_boundedness_question(question):
        return ""
    return (
        "ARCHIVE REVISABILITY / CONSTITUTIONAL BOUNDEDNESS — QUESTION-SCOPED: distinguish protected constitutional invariants "
        "(purpose, identity, governing commitments, source authority/provenance) from revisable canonical knowledge, interpretation, "
        "and provisional experiments. Do not imply that ordinary editorial revision can amend constitutional sources. Explain the "
        "appropriate authorization boundary; require a traceable, versioned proposal and decision record; define an admission/boundary "
        "test based on scope, evidence, coherence, duplication, and operational consequence; preserve prior versions and dissent; "
        "and state that provisional material does not become canonical until validated and approved. Do not invent specific officeholders "
        "or claim an unverified formal constitutional procedure. Explain the relevance of discernment, uncertainty, and resisting premature "
        "certainty in the answer prose. The verified Spirituality Without Escapism resource must be attached only through the Guide's "
        "standard separate Continue Exploring doorway metadata/component: never paste its title, URL, Markdown link, or HTML anchor into "
        "the visitor answer."
    )
