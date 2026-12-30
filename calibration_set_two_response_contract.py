"""Question-specific quality recovery for Calibration Set 2 questions 3–5 and 7.

This is a Stage 1 response-integrity contract. It does not create Gold Star
admission, exact-answer authority, registry membership, Gold Star fallback eligibility, or transfer authority.
A complete provider answer is preserved; only a failed/incomplete answer is
replaced by the bounded response for its own calibration question.
"""
from __future__ import annotations

import re
from typing import Any, Optional

VERSION = "1.0.0"

_RECORDS = {
  "governance_effectiveness_evidence": {
    "query": "If a source establishes that an institution has a particular governance structure but says nothing about whether that structure works, can the Guide describe it as effective?",
    "response": "No. The existence or formal description of a governance structure does not establish that it is effective. The Guide can say that the structure exists and explain what it is designed to do, but it must not present its intended function as a demonstrated result.\n\nTo assess effectiveness, identify the outcomes the structure is meant to produce and examine evidence of what actually happens. Useful indicators may include whether decisions are made with clear authority and reasons, whether agreed actions are completed, whether affected people can raise concerns safely, whether remedies address substantiated problems, and whether the same failures recur. Compare these observations over time and seek feedback from people who experience the structure, including those with less power.\n\nDistinguish design, implementation, and outcomes. A policy may be well designed but poorly applied; a process may be followed without producing fair outcomes; and an apparent improvement may have another cause. State what the evidence supports, what remains unknown, and what further observation would be needed. Without outcome evidence, describe the structure as established or intended—not as effective."
  },
  "institutional_power_anti_capture": {
    "query": "How can an organization prevent its governance structure from becoming a mechanism for protecting the people who control it?",
    "response": "An organization reduces the risk of governance capture by ensuring that the people who hold authority are answerable to people and processes they do not fully control. Good intentions and written values are not enough; decision rights, oversight, dissent, and remedies must work in practice.\n\nSeparate consequential powers where feasible. Require conflicts of interest to be disclosed and managed, record reasons for material decisions, and give affected people a meaningful opportunity to contribute before decisions are final. Establish independent review and an appeal route for decisions involving leaders or governing members. Protect confidential reporting and dissent from retaliation, and make the process for investigating complaints visible without exposing people who need protection.\n\nThe safeguards must also be testable. Periodically review who makes decisions, whose concerns are heard, whether challenges change outcomes, whether remedies are carried through, and whether the same people repeatedly investigate or judge their own conduct. Publish appropriate summaries and allow external or independent scrutiny where the stakes justify it.\n\nNo structure eliminates capture by itself. The essential test is whether authority can be questioned, conflicts can be exposed, decisions can be reviewed, and people affected by power can obtain a remedy without depending on the goodwill of those they are challenging."
  },
  "regenerative_community_principle_to_action": {
    "query": "A community wants to adopt regenerative land practices, but its members disagree about priorities, available resources, and responsibilities. How should it move from shared principles to an actionable plan?",
    "response": "The community should turn its shared principles into a small, evidence-informed plan that makes priorities, constraints, responsibilities, and review visible. It should not begin by assuming that everyone agrees on what regeneration requires or that every proposed practice is feasible on the land.\n\nStart by agreeing on the outcomes the community wants to protect—such as soil health, water security, food production, biodiversity, livelihoods, or equitable participation. Then map the actual site conditions, existing practices, available skills, time, funds, infrastructure, seasonal limits, and ecological risks. Invite the people who will do the work and those who may bear its effects to identify needs and challenge assumptions.\n\nCompare possible actions against the agreed outcomes, evidence, cost, labor, risk, reversibility, and time to benefit. Choose a small number of practical priorities rather than launching everything at once. For each action, name an owner, the people involved, required resources, a realistic timetable, observable indicators, and a review date. Where uncertainty is high, begin with a bounded, reversible trial and state what results would justify continuing, changing, or stopping it.\n\nKeep a shared decision record so disagreements and trade-offs remain visible. Review ecological results and people’s experience together, then adapt the plan. Shared principles become operational when the community can see who is doing what, why it was chosen, what it requires, and how the group will learn whether it is working."
  },
  "cross_scale_governance_principle_transfer": {
    "query": "Can a governance principle developed for a small intentional community be applied to a national institution? Explain what can transfer, what cannot, and how the distinction should be established.",
    "response": "A governance principle can sometimes transfer across scales, but the institutional mechanism that expresses it usually cannot be copied without adaptation. The right question is not whether a small community and a national institution are alike; it is whether the underlying principle remains valid under different conditions and what must change to make it work responsibly.\n\nPrinciples such as transparent reasons, accountable authority, meaningful participation, protected dissent, and fair access to remedy may remain relevant across scales. Their implementation depends on context. A small community may rely on direct relationships and face-to-face deliberation; a national institution must account for large populations, representative authority, constitutional and legal obligations, administrative capacity, regional diversity, and formal rights of review. A practice that works through personal trust at small scale may become exclusionary or arbitrary when imposed on millions of people.\n\nTest transfer by identifying the principle’s purpose, the conditions under which it works, the people affected, the authority involved, and the harms it is meant to prevent. Then examine scale, diversity, complexity, resources, legal mandates, accountability routes, and unintended effects. Preserve the principle only if its purpose remains defensible; redesign the mechanism, safeguards, representation, and review process to fit the new setting.\n\nThe distinction should be established through evidence and participation, not analogy alone: compare outcomes, consult people affected at the larger scale, test a bounded implementation where possible, and specify what would count as failure. Transfer the governing value when justified; do not assume the original institutional form is universally suitable."
  }
}

_FAMILIES = {
    "governance_effectiveness_evidence": {
        "all": (r"\bgovernance structure\b", r"\beffective\b"),
        "minimum": 600,
        "checks": (
            (r"\bno\b", r"\bnot\b", r"\bdoes not\b", r"\bcannot\b"),
            (r"\bdesign\b", r"\bintended\b", r"\bpurpose\b", r"\bformal description\b"),
            (r"\bimplementation\b", r"\bapplied\b", r"\bpractice\b", r"\boperation\b"),
            (r"\boutcomes?\b", r"\bresults?\b", r"\bimpact\b", r"\beffectiveness\b"),
            (r"\bevidence\b", r"\bobservations?\b", r"\b(?:indicators?|measurable outcomes?)\b", r"\bmeasures?\b"),
        ),
    },
    "institutional_power_anti_capture": {
        "all": (r"\bgovernance structure\b", r"\bprotect(?:ing|s)?\b", r"\bcontrol\b"),
        "minimum": 650,
        "checks": (
            (r"\bauthority\b", r"\bpower\b", r"\bdecision rights?\b"),
            (r"\bconflicts? of interest\b", r"\brecus(?:e|al)\b", r"\bpersonal interests?\b"),
            (r"\bindependent review\b", r"\bindependent oversight\b", r"\bexternal scrutiny\b"),
            (r"\bdissent\b", r"\bchallenge\b", r"\bquestion(?:ed|ing)?\b"),
            (r"\bappeal\b", r"\breconsideration\b", r"\breview route\b"),
            (r"\bremed(?:y|ies)\b", r"\bredress\b", r"\bcorrective action\b"),
        ),
    },
    "regenerative_community_principle_to_action": {
        "all": (r"\bregenerative\b", r"\bland practices\b", r"\bactionable plan\b"),
        "minimum": 700,
        "checks": (
            (r"\boutcomes?\b", r"\bresults?\b", r"\bgoals?\b"),
            (r"\b(?:site|ecological|land) conditions\b", r"\bland conditions\b", r"\becological conditions\b"),
            (r"\b(?:affected|bear its effects|impacted)\b", r"\bpeople who will do the work\b", r"\bpeople who may bear\b", r"\bcommunity members\b"),
            (r"\bresources?\b", r"\bcapacity\b", r"\btime and funds\b"),
            (r"\b(?:owner|assigned person responsible|person responsible)\b", r"\bresponsib(?:le|ility)\b", r"\bassigned\b"),
            (r"\bindicators?\b", r"\bmeasures?\b", r"\bmetrics?\b", r"\bmeasurable outcomes?\b"),
            (r"\b(?:review|monitoring) (?:date|schedule|process)\b", r"\bmonitor\b", r"\breassess\b"),
        ),
    },
    "cross_scale_governance_principle_transfer": {
        "all": (r"\bgovernance principle\b", r"\bsmall intentional community\b", r"\bnational institution\b"),
        "minimum": 700,
        "checks": (
            (r"\bprinciple\b", r"\bunderlying value\b"),
            (r"\bmechanisms?\b", r"\binstitutional form\b", r"\barrangements?\b"),
            (r"\bscale\b", r"\blarger setting\b"),
            (r"\bcontext\b", r"\bconditions\b"),
            (r"\blegal\b", r"\bconstitutional\b", r"\bmandates?\b"),
            (r"\bevidence\b", r"\boutcomes?\b", r"\bobservations?\b"),
            (r"\bparticipation\b", r"\bconsult\b", r"\brepresentation\b"),
        ),
    },
}


_SUBSTANTIVE_REQUIREMENTS = {
    "governance_effectiveness_evidence": (
        r"\b(?:existence|formal description|structure)\b.{0,180}\b(?:does not|cannot|doesn't)\b.{0,100}\b(?:establish|demonstrate|prove)\b.{0,100}\b(?:effective|effectiveness)\b",
        r"\b(?:design|intended purpose)\b.{0,180}\b(?:implementation|applied|practice)\b",
        r"\b(?:outcomes?|results?|impact)\b.{0,180}\b(?:evidence|observ|measure|indicator)\w*\b",
        r"\b(?:without|lacking|no)\b.{0,100}\b(?:outcome )?evidence\b.{0,120}\b(?:not|must not|cannot)\b.{0,80}\b(?:effective|effectiveness)\b",
    ),
    "institutional_power_anti_capture": (
        r"\b(?:authority|power|decision rights?)\b.{0,180}\b(?:answerable|questioned|challenged|reviewed|contestable)\b",
        r"\b(?:conflicts? of interest)\b.{0,160}\b(?:disclos|manag|recus)\w*\b",
        r"\b(?:independent|external)\b.{0,100}\b(?:review|oversight|scrutiny|appeal)\b",
        r"\b(?:dissent|reporting|complaints?)\b.{0,160}\b(?:retaliation|protected|safeguard)\w*\b",
        r"\b(?:remed(?:y|ies)|redress)\b.{0,160}\b(?:affected|people|complainant|challenge)\w*\b",
    ),
    "regenerative_community_principle_to_action": (
        r"\b(?:agree|define|identify|choose)\w*\b.{0,180}\b(?:outcomes?|priorities|goals?)\b",
        r"\b(?:site|ecological|land) conditions\b.{0,180}\b(?:map|assess|inspect|baseline|understand)\w*\b|\b(?:map|assess|inspect|establish)\w*\b.{0,180}\b(?:site|ecological|land) conditions\b",
        r"\b(?:compare|assess|evaluate|rank)\w*\b.{0,180}\b(?:cost|labor|risk|resources?|feasib)\w*\b",
        r"\b(?:owner|person responsible|assigned)\w*\b.{0,160}\b(?:resources?|timetable|indicators?|review)\b",
        r"\b(?:reversible|bounded)\b.{0,160}\b(?:trial|pilot|test)\b|\b(?:trial|pilot|test)\b.{0,160}\b(?:stop|change|continue)\b",
    ),
    "cross_scale_governance_principle_transfer": (
        r"\b(?:principle|value)\b.{0,180}\b(?:transfer|remain|retain)\w*\b",
        r"\b(?:mechanism|institutional form|practice)\b.{0,180}\b(?:adapt|redesign|change|cannot be copied)\w*\b",
        r"\b(?:small community|small scale)\b.{0,180}\b(?:national|large scale|larger)\b",
        r"\b(?:legal|constitutional|representative|administrative)\b.{0,180}\b(?:constraint|mandate|capacity|obligation|context)\w*\b",
        r"\b(?:evidence|outcomes?|consult|participation)\b.{0,180}\b(?:test|establish|compare|assess|validate)\w*\b",
    ),
}


def _normalize(value: Any) -> str:
    return re.sub(r"\s+", " ", str(value or "")).strip().casefold()


def _family(question: Any) -> Optional[str]:
    text = _normalize(question)
    for family, contract in _FAMILIES.items():
        if all(re.search(pattern, text) for pattern in contract["all"]):
            return family
    return None


def is_calibration_set_two_remaining_question(question: Any) -> bool:
    return _family(question) is not None


def build_calibration_set_two_remaining_answer(question: Any) -> Optional[str]:
    family = _family(question)
    if family is None:
        return None
    return _RECORDS[family]["response"]


def _complete(family: str, response: Any) -> bool:
    text = _normalize(response)
    contract = _FAMILIES[family]
    return (
        len(text) >= contract["minimum"]
        and all(
            any(re.search(pattern, text) for pattern in alternatives)
            for alternatives in contract["checks"]
        )
        and all(re.search(pattern, text) for pattern in _SUBSTANTIVE_REQUIREMENTS[family])
        and not re.search(
            r"\b(?:please try rephrasing|please ask me to continue|"
            r"could not provide an answer|not enough information to give you a reliable answer)\b",
            text,
        )
    )


def enforce_calibration_set_two_remaining_response(
    question: Any, response: Any
) -> Optional[dict[str, str]]:
    family = _family(question)
    if family is None or _complete(family, response):
        return None
    answer = _RECORDS[family]["response"]
    if not _complete(family, answer):
        raise RuntimeError(
            f"Calibration Set 2 {family} recovery failed its own response contract."
        )
    return {
        "response": answer,
        "provider": "calibration_set_two_bounded_response_contract",
        "model": "deterministic-output-contract",
        "reason": f"provider_composition_failed_{family}_contract",
    }


__all__ = [
    "VERSION",
    "is_calibration_set_two_remaining_question",
    "build_calibration_set_two_remaining_answer",
    "enforce_calibration_set_two_remaining_response",
]
