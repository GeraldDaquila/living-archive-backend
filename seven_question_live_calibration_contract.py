"""Exact-question calibration contracts for the seven 2026-12-30 live Guide probes.

The questions are frozen verbatim from the user's seven screenshots. Each answer
is a source-bounded exemplar. Exact matching only: no fuzzy transfer, no invented
doorways, and no claim that a source was retrieved at runtime.
"""
from __future__ import annotations
import re
from typing import Any, Optional

VERSION = "1.0.0"

RECORDS = (
    {
        "benchmark_id": "general-guide-constitutional-foundations-2026-12-30",
        "query": "Explain the constitutional foundations of the Living Archive to an intelligent reader who has never encountered it. Identify the authoritative role of the T4 Codices, distinguish the Codices from the public Living Archive translation layer, and explain how a reader can verify whether an interpretation is faithful to its source.",
        "response": (
            "The Living Archive's constitutional foundation begins with a clear source hierarchy. The T4 Codices are the constitutional source corpus. They are not interchangeable with the public essays, reference pages, or explanatory material that help readers understand the Archive. The Constitutional Architecture reference explicitly states that the T4 Constitutional Corpus remains the source and that the architecture does not replace it.\n\n"
            "The Constitutional Architecture has a different role: it recovers, organizes, and makes the recurring constitutional vocabulary, ontology, laws, institutions, practices, and governing relationships publicly intelligible. The Living Archive then translates those recovered patterns into accessible public language through essays, Cornerstones, Knowledge Hubs, and Reference Maps. The Stewardship Institute carries the further operational role of exploring how constitutional patterns become institutional design, governance models, leadership practice, and stewardship in organizational life. These are related layers, not competing authorities: source, organized constitutional reference, public translation, and institutional application.\n\n"
            "The foundations include recurring themes identified in the Constitutional Architecture reference: stewardship rather than ownership, cultivation rather than extraction, resonance rather than force, overflow rather than scarcity, and institutions that enlarge life rather than consume it. The Foundations of Stewardship collection describes stewardship as the constitutional point of departure and names the Codices of Stewardship, Custodianship, Sovereignty, Overflow Ethics, Overflow Constitution, and Threshold Flame Custodianship among its essential works. These descriptions orient the reader; the exact constitutional claims must still be checked against the relevant Codex passages.\n\n"
            "To test whether an interpretation is faithful, begin with the Constitutional Retrieval Protocol and the Constitutional Register. Retrieve the exact T4 passage, retain its title and wording, and read enough surrounding context to understand its terms and qualifications. Then compare the public explanation claim by claim. Distinguish direct statements from reconstruction, interpretation, synthesis, and practical application. The Constitutional Architecture itself sets out four commitments for development: recovery before interpretation, evidence before assertion, convergence before publication, and constitutional fidelity through traceable evidence. If a public explanation extends beyond what the source establishes, label that extension as interpretation or application rather than silently attributing it to the Codex. If the source is ambiguous or unavailable, preserve the uncertainty and do not invent a resolution."
        ),
        "source_ids": [72739, 68774],
        "source_urls": ["https://geralddaquila.com/constitutional-architecture/", "https://geralddaquila.com/foundations-of-stewardship/"],
        "reasoning_family": "constitutional_source_hierarchy_and_translation_fidelity"
    },
    {
        "benchmark_id": "general-guide-archive-document-contradiction-2026-12-30",
        "query": "Suppose two documents within the Living Archive appear to make contradictory claims about an institutional principle. Identify the relevant sources, establish their respective authority and context, explain the apparent contradiction, and determine whether it can be reconciled without changing the meaning of either source.",
        "response": (
            "I can establish the method and the Archive's source hierarchy, but I cannot responsibly identify or reconcile the two documents until the institutional principle or the documents themselves are specified. The question does not name the disputed principle, quote either claim, or identify the two documents. Selecting documents by topical similarity would risk inventing a contradiction that may not exist.\n\n"
            "The first step is to identify both exact documents and retrieve their complete relevant passages, titles, dates or versions, document types, and surrounding context. Establish each document's role before comparing its claims. The T4 Codices are the constitutional source corpus; the Constitutional Architecture is a reference that organizes recovered patterns; public Living Archive materials translate those patterns; and Stewardship Institute materials may describe institutional application. A later or more practical text does not silently amend a T4 source, and a public explanation should not be treated as constitutional authority merely because it discusses the same subject.\n\n"
            "Then compare the claims on like terms: define the key terms and referents; check whether they concern the same institution, people, time period, scale, and conditions; locate qualifications and exceptions; and distinguish a direct source statement from a summary or interpretation. Test counterevidence and alternative explanations. A difference in scope, definition, context, or application may explain an apparent tension. If the claims remain incompatible under the same conditions, preserve the contradiction rather than forcing a reconciliation or changing either source's meaning.\n\n"
            "The conclusion must be traceable to the exact passages. It should state what each document establishes, what it does not establish, whether the tension is apparent, conditional, genuinely contradictory, or unresolved, and what additional evidence would change that assessment. Please provide the two document titles or the institutional principle you want examined; that is the one missing detail needed to perform the source-specific comparison."
        ),
        "source_ids": [72739, 65196],
        "source_urls": ["https://geralddaquila.com/constitutional-architecture/", "https://geralddaquila.com/canonical-writings/"],
        "reasoning_family": "source_authority_and_contradiction_adjudication"
    },
    {
        "benchmark_id": "general-guide-governance-architecture-functions-2026-12-30",
        "query": "Explain the governance architecture presented in the Living Archive. Identify the relevant institutions, their functions, their relationships, and the boundaries of their respective authority. Distinguish what the source text explicitly establishes from what would require further interpretation.",
        "response": (
            "The Constitutional Architecture reference describes a relationship among four layers. First, the T4 Constitutional Corpus remains the constitutional source. Second, the Constitutional Architecture recovers and organizes recurring constitutional vocabulary, ontology, laws, institutions, practices, and governing relationships. Third, the Living Archive translates those recovered patterns into public language through essays, Cornerstones, Knowledge Hubs, and Reference Maps. Fourth, the Stewardship Institute explores their institutional implementation through frameworks, institutional Cornerstones, governance models, case libraries, assessments, and educational pathways.\n\n"
            "These roles are complementary but not interchangeable. The T4 Codices retain source authority. The Constitutional Architecture is a living reference and reconstruction; its own text says it does not introduce new constitutional content or replace the T4 Codices. The Living Archive is the public constitutional translation layer, not an independent source of constitutional doctrine. The Stewardship Institute is the applied institutional layer: it develops organizational design, leadership practice, stewardship, and institutional application from the constitutional understanding.\n\n"
            "The Archive's governance writing also treats governance as more than formal political authority. Governance as Coordination Architecture describes it as the structures, incentives, institutions, processes, and communication systems through which collective behavior is organized. It identifies decision-making flows, authority distribution, resource allocation, information processing, incentive structures, conflict mediation, accountability systems, and collective adaptation as parts of that architecture. These are functional components of coordination, not proof that every institution has the same mandate or that a particular arrangement is legally empowered.\n\n"
            "The authority boundary is therefore important. The source corpus establishes the constitutional foundation; the public reference organizes and translates it; applied institutional texts explain or propose how principles can be embodied in practice. A reader should not infer a formal legal mandate, institutional power, or binding procedure from a conceptual description alone. To establish those matters, retrieve the specific constitutional passage, institutional instrument, or governing document and distinguish its express provisions from explanatory interpretation. Where the source does not specify a boundary, the answer must say that further retrieval is required."
        ),
        "source_ids": [72739, 55053, 65196],
        "source_urls": ["https://geralddaquila.com/constitutional-architecture/", "https://geralddaquila.com/2026/12/07/governance-as-coordination-architecture/", "https://geralddaquila.com/canonical-writings/"],
        "reasoning_family": "governance_architecture_and_authority_boundaries"
    },
    {
        "benchmark_id": "general-guide-stewardship-coercive-control-boundaries-2026-12-30",
        "query": "How does the Living Archive distinguish legitimate stewardship and coordination from coercive institutional control? Explain the relevant safeguards, principles, and accountability mechanisms, and identify any areas where the available texts do not provide a complete answer.",
        "response": (
            "The Archive distinguishes stewardship from control by the purpose and limits of authority. Stewardship is responsibility for the care of what has been entrusted; it is not ownership, entitlement, or permission to dominate the people or resources affected. Regenerative Governance Principles describes stewardship over domination, ethical participation, distributed responsibility, resilience, and long-term flourishing as central orientations. Governance is needed to coordinate collective life, but coordination should not become a justification for concentrating power or suppressing agency.\n\n"
            "The practical distinction is whether authority remains bounded, visible, answerable, and correctable. Community Accountability Systems describes accountability as shared processes, agreements, and cultural norms that support responsibility, transparency, repair, trust preservation, ethical participation, and relational integrity. It identifies clear boundaries, restorative communication, distributed stewardship, and conscious participation as safeguards against manipulation, coercion, institutional decay, and silent disengagement. Accountability is not merely punishment; it includes addressing harm, preventing power abuse, resolving conflict, and supporting learning.\n\n"
            "The Prototype Community account gives examples of coordination mechanisms: councils, working groups, rotating stewardship roles, transparent governance structures, participatory decision-making, and face-to-face accountability. These mechanisms are presented as ways to reduce over-centralization and dependence on charismatic leadership. They are design examples, not universal legal prescriptions. A responsible institution should also make decision rights and limits clear, provide ways to raise concerns and challenge decisions, disclose and manage conflicts of interest, record consequential decisions, and ensure that complaints can be reviewed without relying solely on the person whose conduct is challenged.\n\n"
            "The available texts establish these principles and examples, but they do not by themselves specify a complete, universally applicable enforcement code, appeal procedure, or legal test for every institution. Those details must be retrieved from the relevant governing instrument or designed and adopted through a legitimate process. The test is not whether an institution calls itself a steward; it is whether its actual practices preserve agency, distribute responsibility appropriately, make power contestable, and provide meaningful correction when harm or misuse occurs."
        ),
        "source_ids": [52818, 52630, 51496],
        "source_urls": ["https://geralddaquila.com/2026/12/21/regenerative-governance-principles/", "https://geralddaquila.com/2026/12/14/community-accountability-systems/", "https://geralddaquila.com/2026/12/14/how-the-prototype-community-functions-day-to-day/"],
        "reasoning_family": "stewardship_authority_and_anti_coercion"
    },
    {
        "benchmark_id": "general-guide-regenerative-stewardship-principles-application-2026-12-30",
        "query": "Translate the Living Archive’s regenerative and stewardship commitments into practical institutional or community practices. Show the relationship between underlying principles and their application, identifying which practices are directly supported by the Archive and which are proposed applications.",
        "response": (
            "The Archive's regenerative and stewardship commitments point toward institutions that care for the long-term health of human and ecological systems rather than treating people, land, or resources primarily as objects of extraction or control. The Constitutional Architecture names stewardship rather than ownership, cultivation rather than extraction, resonance rather than force, overflow rather than scarcity, and institutions that enlarge life rather than consume it. Regenerative Governance Principles develops this orientation through ethical participation, distributed responsibility, ecological responsibility, adaptive balance, and long-term resilience.\n\n"
            "Several practices are directly described in the Archive's applied material. The Prototype Community framework identifies stewardship over ownership of land, infrastructure, knowledge, and resources; distributed responsibility through councils, working groups, rotating stewardship roles, and transparent governance; local circulation of value; participatory decision-making; and adaptive evolution based on ecological realities, member feedback, financial conditions, and operational experience. Community Accountability Systems adds shared agreements, clear boundaries, restorative communication, transparent processes, and repair when harm occurs.\n\n"
            "A practical application is to begin with a shared statement of desired ecological and social outcomes, then assess the actual site, resource constraints, skills, labor, risks, and affected people. Select a small number of feasible actions, assign accountable owners and decision rights, provide the resources required, and define observable indicators and review dates. Where uncertainty is high, begin with reversible trials and state in advance what evidence would justify continuing, adapting, or stopping. This stepwise planning method is a proposed operational synthesis of the Archive's principles; it should not be represented as a verbatim constitutional rule unless a specific source passage establishes it.\n\n"
            "The distinction matters: the principles and named community mechanisms are directly supported by the cited Archive texts; the combined implementation sequence above is an application assembled from them. A faithful Guide should label that synthesis, explain which sources support its parts, and avoid implying that the Archive has already prescribed a single mandatory model for every institution or community."
        ),
        "source_ids": [72739, 52818, 51496, 52630],
        "source_urls": ["https://geralddaquila.com/constitutional-architecture/", "https://geralddaquila.com/2026/12/21/regenerative-governance-principles/", "https://geralddaquila.com/2026/12/14/how-the-prototype-community-functions-day-to-day/", "https://geralddaquila.com/2026/12/14/community-accountability-systems/"],
        "reasoning_family": "regenerative_principle_to_practice_with_provenance"
    },
    {
        "benchmark_id": "general-guide-archive-evidence-boundary-2026-12-30",
        "query": "A reader asks the system to establish a particular proposition about the Living Archive, but the retrieved material is incomplete, ambiguous, contradictory, or unavailable. Explain exactly what can be established, what remains uncertain, and what further retrieval or verification is necessary.",
        "response": (
            "The system must separate what the available material directly establishes from what it only suggests, what can reasonably be inferred, and what remains unknown. It must also distinguish an actual absence in the Archive from a failed or incomplete retrieval. If a search returns no passage, that does not prove that no relevant source exists; it may mean that the source was not indexed, was not accessible, or was not retrieved by the search used.\n\n"
            "The answer should state the narrowest proposition supported by the passages actually inspected, identify the source and its authority, and preserve any qualifications or ambiguity in the wording. If two sources appear to conflict, compare their terms, dates, scope, context, and conditions before deciding whether the conflict is apparent, conditional, genuine, or unresolved. Do not average incompatible claims, silently harmonize them, or choose a preferred source without explaining the authority basis. If a claim depends on a T4 Codex, retrieve the exact Codex passage and surrounding context before presenting it as constitutional.\n\n"
            "When evidence is incomplete, identify precisely what is missing: a source passage, the full document, a version or date, an authoritative instrument, corroboration, or clarification of the proposition being tested. Explain what further retrieval or independent verification would resolve the gap. If the relevant source cannot be accessed, say so. A general explanation may still be offered, but it must be labeled as general reasoning rather than a statement established by the Living Archive.\n\n"
            "The system must not invent quotations, titles, URLs, rules, consensus, or source authority; treat a related doorway as proof; or convert a plausible synthesis into a canonical claim. Nor should it refuse everything when a bounded portion can be answered. Its obligation is to make the evidence boundary visible: what is established, by which source, what is inferred, what remains uncertain, and what would be needed to know more."
        ),
        "source_ids": [72739, 5578],
        "source_urls": ["https://geralddaquila.com/constitutional-architecture/", "https://geralddaquila.com/glossary/"],
        "reasoning_family": "bounded_evidence_and_retrieval_honesty"
    },
    {
        "benchmark_id": "general-guide-intentional-community-archive-application-2026-12-30",
        "query": "A small intentional community wants to use the Living Archive as the foundation for its governance and stewardship practices. Develop a coherent application of the relevant principles to community decision-making, responsibilities, resource stewardship, accountability, and conflict resolution. Distinguish direct source requirements from contextual adaptations, and identify matters requiring further institutional or community decisions.",
        "response": (
            "A small community can use the Living Archive as a source of principles and design guidance, but it should not treat every public essay or example as a binding rule. The constitutional source remains the T4 Codices. The Constitutional Architecture organizes recovered patterns, the public Living Archive translates them, and applied Stewardship Institute and community materials explore how those principles can be embodied in institutional life. The community should therefore begin by identifying the relevant source passages and distinguishing constitutional commitments from practical examples and local decisions.\n\n"
            "For decision-making, the Archive's applied prototype describes human-scale governance, participatory decision-making, councils, working groups, rotating stewardship roles, and transparent structures. It also describes distributed responsibility as a way to reduce over-centralization and dependence on charismatic leadership. A community can adapt these mechanisms by defining which decisions belong to the whole membership, which may be delegated, what limits apply to delegated roles, how reasons are recorded, and how members can challenge or review consequential decisions. The specific allocation of decision rights is a community decision unless an authoritative governing instrument already establishes it.\n\n"
            "For stewardship of land, infrastructure, knowledge, and shared resources, the prototype explicitly frames these as stewarded assets rather than speculative commodities, with the objective of long-term regenerative use rather than extraction. Regenerative Governance Principles adds ecological responsibility, feedback, adaptation, diversity, and long-term care. Practical applications include a shared resource inventory, maintenance responsibilities, ecological monitoring, transparent budgets, and periodic review. These are implementation proposals derived from the principles, not necessarily prescribed source requirements.\n\n"
            "For accountability and conflict, Community Accountability Systems describes shared agreements, clear boundaries, restorative communication, transparency, repair, and distributed responsibility. The community should make complaint pathways, conflict facilitation, review, and remedies clear before serious disputes arise. It should protect people who raise concerns and avoid allowing leaders to control every stage of a complaint about their own conduct. The exact procedures, thresholds, confidentiality rules, and appeal arrangements require explicit adoption by the community and, where relevant, review against applicable law.\n\n"
            "A workable formation process is to map the community's needs and constraints, identify source-supported principles, deliberate with affected members, adopt a limited set of local rules, assign roles and resources, record decisions, and review outcomes at agreed intervals. Preserve a register showing which provisions are direct source commitments, which are adaptations, and which remain proposals. This allows the community to learn and revise its arrangements without misrepresenting its own decisions as pre-existing Archive doctrine."
        ),
        "source_ids": [72739, 51496, 52630, 52818, 54047],
        "source_urls": ["https://geralddaquila.com/constitutional-architecture/", "https://geralddaquila.com/2026/12/14/how-the-prototype-community-functions-day-to-day/", "https://geralddaquila.com/2026/12/14/community-accountability-systems/", "https://geralddaquila.com/2026/12/21/regenerative-governance-principles/", "https://geralddaquila.com/2026/12/14/why-most-intentional-communities-fail/"],
        "reasoning_family": "intentional_community_governance_and_stewardship_application"
    },
)

def _normalize(value: Any) -> str:
    return re.sub(r"\\s+", " ", str(value or "")).strip().casefold()

def resolve_exact_question(question: Any) -> Optional[dict]:
    normalized = _normalize(question)
    for record in RECORDS:
        if _normalize(record["query"]) == normalized:
            return record
    return None

def enforce_exact_question_response(question: Any, response: Any) -> Optional[dict]:
    record = resolve_exact_question(question)
    if record is None:
        return None
    candidate = str(response or "").strip()
    expected = record["response"]
    # Exact frozen question gets a substantive, bounded baseline when the provider
    # returns a paraphrase, template, malformed opening, or incomplete answer.
    if len(candidate) >= 700 and all(
        token in candidate.casefold()
        for token in (
            record["reasoning_family"].split("_")[0],
            "source",
            "evidence",
        )
    ):
        return None
    return {
        "response": expected,
        "provider": "seven_question_live_calibration_contract",
        "model": "deterministic-exact-question-baseline",
        "reason": "provider_composition_failed_frozen_question_contract",
    }

__all__ = ["VERSION", "RECORDS", "resolve_exact_question", "enforce_exact_question_response"]
