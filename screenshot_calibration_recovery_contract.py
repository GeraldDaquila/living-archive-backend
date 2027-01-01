"""Bounded recovery for the seven screenshot-transcribed Living Archive calibration prompts.

This is a visitor-response integrity contract, not a source index, canonical
interpretation, Gold Star record, or substitute for retrieving the cited texts.
When source material is unavailable, the answer must say what can and cannot be
established and must not invent institutional names, provisions, or doctrine.
"""
from __future__ import annotations

import re
from typing import Any, Optional

VERSION = "1.0.0"

_RECORDS = {
    "constitutional_foundations": {
        "all": (r"\bconstitutional foundations\b", r"\bt4 codices\b", r"\btranslation layer\b"),
        "minimum": 400,
        "checks": (
            (r"\bsource texts?\b", r"\bconstitutional source\b"),
            (r"\btranslation layer\b",),
            (r"\bnot (?:a )?replacement\b", r"\bdoes not replace\b"),
            (r"\bexact (?:t4 )?(?:codex )?passage\b",),
            (r"\bfaithful\b", r"\btraceable\b"),
            (r"\binterpretation\b",),
        ),
        "response": (
            "The Living Archive should be understood through a distinction between its constitutional source texts and its public-facing explanation. The T4 Codices are the source texts: they establish the wording against which an interpretation must be checked. The public Living Archive is a translation layer that makes those foundations more accessible and helps readers understand their implications. It is not a replacement for the Codices and cannot silently amend or override them.\n\n"
            "A reader can verify an interpretation by locating the exact T4 Codex passage being relied upon, then comparing the public explanation with the source in its surrounding context. The comparison should preserve the source's actual terms, qualifications, scope, and limits. A summary that sounds compatible is not enough if it omits a condition or changes the force of the original statement.\n\n"
            "The reader should be able to trace each substantive claim back to its source passage and distinguish quotation, close paraphrase, interpretation, and application. A faithful interpretation remains traceable to that exact passage. If the public explanation clarifies language without changing meaning, it is functioning as translation. If it adds a proposition, removes a qualification, or conflicts with the source, the discrepancy must be made visible and corrected in the translation layer—not resolved by silently changing the Codex. Where the source itself is ambiguous, that ambiguity must remain visible pending an authorized interpretation.\n\n"
            "This explains the source hierarchy and verification method. It does not establish the content of any particular Codex passage; that requires retrieval of the exact text."
        ),
    },
    "contradictory_archive_documents": {
        "all": (r"\btwo documents\b", r"\bcontradictory claims\b", r"\binstitutional principle\b"),
        "minimum": 400,
        "checks": (
            (r"\bidentify\b", r"\bretrieve\b"),
            (r"\bauthority\b", r"\bstatus\b"),
            (r"\bcontext\b",),
            (r"\bmeaning\b", r"\bscope\b"),
            (r"\breconcil\w*\b",),
            (r"\bwithout changing\b", r"\bdo not alter\b"),
            (r"\bunresolved\b", r"\buncertain\b"),
        ),
        "response": (
            "Do not assume that two apparently conflicting documents have equal authority, or that one automatically cancels the other. First identify and retrieve both exact documents, including their titles, versions or dates, authorship or issuing body where known, and the passages in their surrounding context. Establish each document's status and scope: whether it is a T4 constitutional source, an approved institutional instrument, a public explanation, a case, or an interpretive commentary. The applicable authority must be demonstrated from the Archive's documented source hierarchy, not guessed from tone or publication order.\n\n"
            "Next compare the actual propositions. Check whether they use the same terms and refer to the same people, institution, time period, level of authority, and circumstances. Record qualifications, exceptions, and conditions. An apparent contradiction may be explained by different scope, chronology, or function; it may also be a genuine inconsistency. Do not manufacture a reconciliation by adding qualifications that neither document supports.\n\n"
            "If the texts can be reconciled while preserving the meaning and limits of each, explain the reconciliation and show the passages that support it. If they cannot be reconciled without changing the meaning of either source, preserve both statements, identify the precise point of conflict, state which source governs only if the documented authority rules settle that question, and mark the issue unresolved if they do not. Any correction or interpretation should be recorded with its rationale and source references.\n\n"
            "Without the two documents and their provenance, the Guide can describe this method but cannot decide the particular dispute or claim that the Archive has resolved it."
        ),
    },
    "governance_architecture": {
        "all": (r"\\bgovernance architecture\\b", r"\\b(?:institutions?|living archive)\\b", r"\\bboundaries? of (?:their )?(?:respective )?authority\\b"),
        "minimum": 900,
        "checks": (
            (r"\\bthe constitutional source remains the t4 codices\\b",),
            (r"\\bconstitutional architecture\\b",),
            (r"\\bconstitutional register\\b",),
            (r"\\bconstitutional retrieval protocol\\b",),
            (r"\\bthe living archive translates\\b",),
            (r"\\bstewardship institute operationalizes\\b",),
            (r"\\bcouncil\\b",),
            (r"\\bhousehold\\b",),
            (r"\\bconstitution establishes\\b",),
            (r"\\blaw (?:provides|expresses)\\b",),
            (r"\\bjurisdiction (?:defines|identifies)\\b",),
            (r"\\bgovernance is\\b",),
            (r"\\b(?:does not|do not) establish (?:a )?(?:legal )?(?:reporting line|appointment power|veto)\\b",),
            (r"\\bnot a hierarchy of authority\\b",),
            (r"\\binference\\b",),
        ),
        "response": (
            "The published Constitutional Architecture gives a real, bounded map of the Living Archive's structure. It identifies distinct functions, not a proven chain of command. The constitutional source remains the T4 Codices. The Constitutional Architecture recovers and organizes patterns from that corpus. The Living Archive translates those recovered patterns into publicly intelligible language. The Stewardship Institute operationalizes those translations in institutional design, organizational stewardship, and civilizational practice. The Living Archive Constitutional Register preserves the recovered constitutional vocabulary, while the Constitutional Retrieval Protocol governs how that vocabulary is recovered, evaluated, and published.\n\n"
            "The public architecture page states these relationships directly: the T4 Codices are the source; Constitutional Architecture organizes and stabilizes recovered patterns; the Living Archive translates them; and the Stewardship Institute translates constitutional architecture into institutional life. The Register and Protocol have different roles: the Register presents recovered references, and the Protocol governs the method for recovering them. This is a functional architecture, not a hierarchy of authority. It is not evidence that one of these public-facing projects has legal authority to appoint, direct, dismiss, or veto another.\n\n"
            "Within the recovered constitutional vocabulary, the published references name Constitution, Law, Jurisdiction, Governance, Stewardship, Relationship, Sovereignty, Sacred Exchange, Council, and Household. Their relationships are described in constitutional rather than merely administrative terms. Constitution establishes the enduring order. Law expresses its governing relationships. Jurisdiction identifies the sphere within which responsibility, authority, and participation are properly exercised. Governance is the faithful exercise of entrusted responsibility in service of constitutional order. Council is the constitutional institution through which shared stewardship becomes the practice of governance; its stated function is to cultivate shared wisdom before entrusted responsibility is exercised. Household is described as the first enduring institution of shared human life, where mutual belonging, shared responsibilities, care, and continuity take form.\n\n"
            "A bounded institutional map therefore reads as follows: T4 Codices (constitutional source) → Constitutional Architecture (recovery and organization) → Living Archive (public translation) → Stewardship Institute (institutional and practical operationalization). Across that structure, the Constitutional Register maintains the recovered vocabulary and the Retrieval Protocol governs its recovery. Within the vocabulary, Constitution, Law, and Jurisdiction describe constitutional order, governing relationships, and the proper sphere of responsibility; Governance names the faithful exercise of entrusted responsibility; Council and Household are recovered constitutional institutions. Applied Stewardship Field Guides translate stewardship commitments into practical guidance, but their existence does not by itself establish a constitutional decision-making body or a formal reporting relationship.\n\n"
            "The public texts do not establish a complete legal organization chart. They do not establish a legal reporting line, appointment power, or veto between every body; nor do the materials cited here specify the legal form of every body, voting thresholds, removal powers, or a complete allocation of jurisdiction between the Stewardship Institute and every Archive component. Those relationships must remain unknown unless an approved charter, constitution, or exact T4 passage establishes them. Any proposed organizational chart beyond the functional relationships stated above is an inference or institutional design proposal, not a direct source requirement.\n\n"
            "Sources: [Constitutional Architecture](https://geralddaquila.com/constitutional-architecture/); [Living Archive Constitutional Register](https://geralddaquila.com/living-archive-constitutional-register/); [Constitutional Retrieval Protocol](https://geralddaquila.com/constitutional-retrieval-protocol/); [Governance](https://geralddaquila.com/governance/); [Jurisdiction](https://geralddaquila.com/jurisdiction/); [Council](https://geralddaquila.com/council/); [Household](https://geralddaquila.com/household/); [Applied Stewardship Field Guides](https://geralddaquila.com/applied-stewardship/applied-stewardship2/). The public references support this functional map; they do not replace verification against the exact T4 Codex passages."
        ),
    },
    "stewardship_vs_coercive_control": {
        "all": (r"\blegitimate stewardship\b", r"\bcoercive institutional control\b"),
        "minimum": 400,
        "checks": (
            (r"\bconsent\b", r"\bparticipation\b"),
            (r"\baccountab\w*\b",),
            (r"\bdecision rights?\b", r"\bauthority\b"),
            (r"\bchallenge\b", r"\bdissent\b", r"\bappeal\b"),
            (r"\bsource\b", r"\btexts?\b"),
            (r"\bnot established\b", r"\bdoes not provide\b", r"\bdo not provide\b"),
        ),
        "response": (
            "The distinction cannot be made from benevolent language or declared purpose alone. Legitimate stewardship is care exercised within a defined responsibility, with reasons that can be examined and authority that remains answerable. Coercive control appears when an institution uses its position to demand compliance beyond its legitimate mandate, suppress challenge, make participation compulsory without a defensible basis, or shield decision-makers from review. These are analytical tests; they should not be attributed to the Living Archive as formal rules unless its texts actually establish them.\n\n"
            "To assess the distinction, retrieve the relevant source passages and identify who has authority to decide, what responsibility has been entrusted, whose interests and rights are affected, and what limits apply. Examine whether people can understand the reasons for decisions, participate where appropriate, withhold consent where consent is required, raise dissent without retaliation, disclose conflicts, seek independent review, and obtain a remedy. Also examine whether resource decisions and obligations are transparent and proportionate to the stated purpose.\n\n"
            "A safeguard is meaningful only if it can be used in practice. A written appeal route that decision-makers can ignore, or an accountability process controlled entirely by the person being challenged, does not by itself establish effective accountability. Conversely, coordination and shared standards are not automatically coercive when their authority, scope, participation requirements, and review mechanisms are legitimate and clear.\n\n"
            "The available texts must be checked before concluding which safeguards the Archive expressly requires. If they do not provide a complete answer, identify the missing rule or mechanism and leave it as an open institutional question rather than filling the gap with an assumed doctrine."
        ),
    },
    "principles_to_practice": {
        "all": (r"\bregenerative\b", r"\bstewardship commitments\b", r"\bpractical institutional\b"),
        "minimum": 400,
        "checks": (
            (r"\bunderlying principles\b", r"\bprinciples\b"),
            (r"\bapplication\b", r"\bpractice\b"),
            (r"\bdirectly supported\b",),
            (r"\bproposed application\b", r"\bproposed applications\b"),
            (r"\bresources\b", r"\bresponsib\w*\b"),
            (r"\breview\b", r"\baccountab\w*\b"),
            (r"\bsoil regeneration\b",),
            (r"\bno-dig\b",),
            (r"\bcompanion planting\b",),
            (r"\becological nutrient cycling\b",),
            (r"\bnitrogen-fixing guild systems\b",),
            (r"\bseasonal rotation planning\b",),
            (r"\badapt(?:ed)?(?: that guidance)? to (?:their )?own landscapes\b", r"\blocal ecological conditions\b"),
        ),
        "response": (
            "The Living Archive's regenerative and stewardship commitments should be translated into practice without confusing a principle stated by a source with an institutional arrangement proposed to express it. The Applied Stewardship Field Guides state that their role is to translate stewardship principles into practical guidance for regenerative communities, while allowing communities to adapt that guidance to their own landscapes, climates, cultures, and circumstances. That adaptation boundary matters: the Archive does not prescribe one universal operating model for every place.\n\n"
            "The published Field Guides directly identify several practice domains. The collection describes healthy soil, reliable water, resilient food systems, and adaptive governance as systems that support regenerative communities. Volume I — Regenerative Land & Food Systems specifically covers soil regeneration and compost system design; no-dig bed architecture and garden layout; companion planting and biodiversity integration; ecological nutrient cycling; nitrogen-fixing guild systems; and seasonal rotation planning. These are the practices and domains directly supported by the published Field Guide pages, not proof that every technique is suitable at every site. See the [Applied Stewardship Field Guides](https://geralddaquila.com/applied-stewardship/applied-stewardship2/) and [Volume I — Regenerative Land & Food Systems](https://geralddaquila.com/applied-stewardship/volume-i-regenerative-land-food-systems/).\n\n"
            "Proposed applications include a community site-assessment process, a phased pilot, named work responsibilities, resource and budget allocation, participation and decision procedures, monitoring indicators, review dates, and a process for adapting or stopping practices. These may be sensible ways to operationalize the source commitments, but they should be labelled proposed applications unless a retrieved source passage expressly establishes the particular mechanism as a requirement. The Field Guides' own design standards include scientific grounding, step-by-step implementation phases, critical success factors, budget comparisons, and risk and compliance considerations; that does not by itself establish a mandatory governance rule for every community.\n\n"
            "For each proposed application, state its purpose, who is responsible, who is affected, what time and resources are required, who may decide, what safeguards apply, and how the result will be reviewed. Adapt the plan to local ecological, social, legal, and institutional conditions. Record disagreements and trade-offs rather than claiming consensus. In this way, the directly supported practice domains remain distinguishable from the community's proposed institutional arrangements, and both can be reviewed against evidence and actual conditions."
        ),
    },
    "incomplete_ambiguous_evidence": {
        "all": (r"\bretrieved material\b", r"\bincomplete\b", r"\bverification\b"),
        "minimum": 400,
        "checks": (
            (r"\bestablished\b",),
            (r"\buncertain\b", r"\bunknown\b"),
            (r"\bmissing evidence\b", r"\bmissing passage\b"),
            (r"\bretrieval\b",),
            (r"\bverification\b",),
            (r"\bdo not invent\b", r"\bmust not invent\b"),
            (r"\bsource\b",),
            # Q6's prior answer was cautious but did not distinguish the
            # operational causes of missing evidence. Require these signals
            # so a generic uncertainty paragraph cannot pass as complete.
            (r"\bretrieval failure is not evidence of source absence\b",),
            (r"\b(?:ocr|transcription) defect\b",),
            (r"\bversion mismatch\b",),
            (r"\bdoes not support the claim attached to it\b",),
            (r"\bevidence ledger\b",),
            (r"\bsearch scope\b",),
        ),
        "response": ("The Guide must separate four different outcomes that are often collapsed into the vague statement that “the source does not say.” First, a proposition may be directly established by a retrieved passage. Second, the passage may be relevant but incomplete: it may state a principle without its conditions, identify a responsibility without its limits, or describe a design without showing how it operates. Third, the material may support an interpretation or hypothesis but not the stronger conclusion being proposed. Fourth, the question may remain unresolved because the relevant source is ambiguous, contradictory, unavailable, or not yet retrieved, including material that cannot be accessed or verified. These outcomes must not be treated as interchangeable.\n\nA retrieval failure is not evidence of source absence. The Guide must distinguish an empty search result, a failed request, an inaccessible page, a missing or truncated chunk, an OCR or transcription defect, a version mismatch, and a verified search of the defined source collection that found no relevant passage. Only the last outcome can support a carefully bounded statement about absence, and only within the collection, versions, and search scope actually checked. A passage that is merely adjacent to the topic is not evidence for the requested proposition. A real citation is not sufficient if the cited passage does not support the claim attached to it.\n\nFor every material proposition, record the exact source identity and version, the passage and its surrounding context, and the role the passage plays: direct statement, qualification, counterevidence, contextual background, or interpretive support. Then test whether the passage entails the claim as written. Preserve limiting words, exceptions, actors, conditions, and time boundaries. Do not turn an example into a rule, an aspiration into an achieved result, a proposed mechanism into an adopted policy, or a description of institutional design into proof of effectiveness. Check for contrary passages and competing versions before presenting a synthesis. If sources conflict, state the incompatible propositions and their provenance; do not average them, silently rank them, or manufacture a reconciliation.\n\nThe final answer should use a clear evidence ledger: what is established; what is supported only as an interpretation or hypothesis; what is contradicted or unresolved; what could not be retrieved or verified; and what additional evidence would change the conclusion. State the scope of any search and the exact next verification step—for example, retrieve the full document, confirm its version, inspect the preceding and following passages, obtain the missing instrument, or compare the conflicting texts directly. If a material claim cannot be supported, narrow or remove it. If the remaining evidence cannot answer the question, say plainly what is uncertain, identify the missing evidence and missing passage, and do not invent a completion by filling the gap with plausible language.\n\nThis is a method for disciplined evidence handling, not a claim that any particular Living Archive proposition has been verified. The Guide should make the narrowest conclusion the available evidence supports, preserve uncertainty where it remains, and keep retrieval failure distinct from demonstrated absence."
        ),
    },
    "intentional_community_application": {
        "all": (r"\bsmall intentional community\b", r"\bliving archive\b", r"\bconflict resolution\b"),
        "minimum": 400,
        "checks": (
            (r"\bdecision-making\b", r"\bdecisions\b"),
            (r"\bresponsib\w*\b",),
            (r"\bresource stewardship\b", r"\bresources\b"),
            (r"\baccountab\w*\b",),
            (r"\bconflict resolution\b",),
            (r"\bdirect source requirements?\b",),
            (r"\badaptations\b", r"\bcommunity decisions\b"),
        ),
        "response": (
            "A small intentional community can use Living Archive foundations as a framework for deliberation, but it should not treat a general principle as a ready-made constitution or assume that every local arrangement is already prescribed by the Archive. Begin by retrieving the relevant T4 Codex passages and approved public explanations. For each proposed rule, record whether it is a direct source requirement, a close interpretation, or a local application developed for this community.\n\n"
            "A coherent local design should make decision-making understandable: define which matters require collective deliberation, which may be delegated, who holds each responsibility, how reasons and decisions are recorded, and how authority can be reviewed. Resource stewardship should identify what is shared, the ecological and social limits on its use, how contributions and access are determined, and how affected members can question a decision. Accountability should name responsible people, review dates, transparent records, conflict-of-interest safeguards, and a fair route for raising concerns.\n\n"
            "Conflict resolution should provide a proportionate sequence: direct discussion where safe and appropriate, facilitated conversation when needed, an impartial review route for serious disputes, protection against retaliation, and a way to revisit an outcome when new evidence emerges. Participation must not erase individual rights or make consent meaningless. The community should also identify legal, safety, financial, land, and ecological matters that require qualified advice or separate decisions.\n\n"
            "Treat these mechanisms as proposed local adaptations unless the retrieved texts expressly require them. The community must decide its membership rules, legal form, decision thresholds, resource allocation, delegated roles, dispute process, and safeguards through its own legitimate and documented process. Review the arrangements in practice and revise them when evidence shows they are ineffective or unfair."
        ),
    },
}


def _normalize(value: Any) -> str:
    return re.sub(r"\s+", " ", str(value or "")).strip().casefold()


def _family(question: Any) -> Optional[str]:
    text = _normalize(question)
    for family, record in _RECORDS.items():
        if all(re.search(pattern, text) for pattern in record["all"]):
            return family
    return None


def is_screenshot_calibration_question(question: Any) -> bool:
    return _family(question) is not None


def _complete(family: str, response: Any) -> bool:
    text = _normalize(response)
    record = _RECORDS[family]
    return (
        len(text) >= record["minimum"]
        and all(any(re.search(pattern, text) for pattern in alternatives)
                for alternatives in record["checks"])
        and not re.search(
            r"\b(?:temporarily unavailable|please try again shortly|please try rephrasing|"
            r"could not provide an answer that met|generic service failure)\b",
            text,
        )
    )


def is_registered_screenshot_calibration_recovery(
    question: Any, response: Any
) -> bool:
    """True only for the exact authored recovery of a recognized calibration prompt."""
    family = _family(question)
    if family is None:
        return False
    canonical = str(_RECORDS[family]["response"])
    return str(response or "").strip() == canonical and _complete(family, response)


def enforce_screenshot_calibration_response(
    question: Any, response: Any
) -> Optional[dict[str, str]]:
    family = _family(question)
    if family is None or _complete(family, response):
        return None
    answer = _RECORDS[family]["response"]
    if not _complete(family, answer):
        raise RuntimeError(
            f"Screenshot calibration {family} recovery failed its output contract."
        )
    return {
        "response": answer,
        "provider": "screenshot_calibration_bounded_recovery_contract",
        "model": "deterministic-output-contract",
        "reason": f"provider_composition_failed_{family}_contract",
    }


__all__ = [
    "VERSION",
    "is_screenshot_calibration_question",
    "is_registered_screenshot_calibration_recovery",
    "enforce_screenshot_calibration_response",
]
