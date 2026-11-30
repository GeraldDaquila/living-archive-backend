"""Question-scoped contract for distinguishing community-held cultural meaning from outsider interpretation.

This is an interpretive discipline, not a claim that communities are internally unanimous
or that any single member automatically speaks for everyone.
"""
from __future__ import annotations

import re
from typing import Any


QUESTION_PATTERN = re.compile(
    r"(?=.*\b(?:cultural|community|shared)\b)"
    r"(?=.*\b(?:symbol|symbols|meaning|interpretation)\b)"
    r"(?=.*\b(?:outsider|external|community|members)\b).*",
    re.I | re.S,
)


def is_cultural_symbol_interpretation_question(question: str) -> bool:
    q = " ".join(str(question or "").split())
    return bool(QUESTION_PATTERN.search(q) and re.search(
        r"\b(?:how|should|distinguish|difference|interpret|meaning)\b", q, re.I
    ))


def build_cultural_symbol_interpretation_instruction(question: str = "") -> str:
    if not is_cultural_symbol_interpretation_question(question):
        return ""
    return (
        "COMMUNITY CULTURAL-SYMBOL INTERPRETATION: Distinguish (1) accounts offered by "
        "people who participate in the relevant community, (2) the symbol's situated use "
        "and lived practice, (3) internal plurality and change, and (4) an outsider's "
        "interpretation and standpoint. Do not equate community with unanimity, infer "
        "consensus from one spokesperson, or treat a leader/elder/institution as the "
        "automatic owner of meaning. Treat outsider readings as provisional and explicitly "
        "situate their assumptions and context limits. Explain how interpretive standing "
        "depends on the question, relationship, context, and people affected; respect "
        "privacy, sacred restrictions, consent, and refusal to disclose. Include a concrete "
        "clearly hypothetical example and a practical evidence method. Distinguish testimony, "
        "observed practice, inference, and unknowns. Never invent the meaning of a particular "
        "symbol or attribute a formal definition/doctrine to the Living Archive without a "
        "verified source. Preserve disagreement, minority accounts, generational variation, "
        "and change instead of flattening them into a single community voice."
    )


def evaluate_cultural_symbol_interpretation_response(question: str, response: str) -> dict[str, Any]:
    if not is_cultural_symbol_interpretation_question(question):
        return {"applicable": False, "passed": True, "failures": []}
    text = " ".join(str(response or "").casefold().split())
    checks = {
        "community_accounts": bool(re.search(r"\b(?:community|members|people)\b.{0,220}\b(?:accounts|say|describe|explain|testimony|asked)\b", text)),
        "lived_practice_and_context": bool(re.search(r"\b(?:practice|used|use|ceremon|everyday|ordinary|context|history)\b", text)),
        "internal_plurality": bool(re.search(r"\b(?:disagreement|different|plural|variation|not unanimous|not a single voice|differ across)\b", text)),
        "outsider_standpoint": bool(re.search(r"\boutsider\b.{0,240}\b(?:interpretation|reading|assumption|standpoint|provisional|hypothesis)\b", text)),
        "situated_interpretive_authority": bool(re.search(r"\b(?:authority|standing|entitled|permission|consent)\b", text)),
        "non_unanimity_guard": bool(re.search(r"\b(?:not unanimous|not a single voice|do not assume.*(?:consensus|unanimity)|without assuming.*(?:consensus|unanimity))\b", text)),
        "concrete_example": bool(re.search(r"\b(?:for example|for instance|imagine|suppose)\b", text)),
        "evidence_method": bool(re.search(r"\b(?:testimony|accounts|evidence|ask|compare)\b", text)),
        "archive_provenance_boundary": bool(re.search(r"\b(?:not.*(?:formal definition|doctrine)|without.*(?:verified|source)|general interpretive method|verified source)\b", text)),
    }
    failures = [name for name, passed in checks.items() if not passed]
    return {"applicable": True, "passed": not failures, "checks": checks, "failures": failures}


def build_cultural_symbol_interpretation_recovery() -> str:
    """Return a bounded answer that satisfies the cultural-symbol contract."""
    return (
        "The Guide should not treat an outsider's reading as the symbol's meaning, "
        "or assume that a community has only one uncontested reading. A community is not a single voice. It should distinguish "
        "what community members say, how the symbol is used in lived practice, how accounts "
        "differ within the community, and what an outsider brings to the interpretation.\\n\\n"
        "Ask people who participate in the relevant community how they understand the symbol, "
        "when it matters, and how they learned its meaning. Consider its use in ceremonies, "
        "relationships, stories, work, and ordinary life. Do not infer consensus from one "
        "spokesperson: meanings may differ across families, generations, roles, places, and "
        "individuals. Preserve disagreement and change rather than inventing one official voice.\\n\\n"
        "An outsider's interpretation should be identified as a provisional reading shaped by "
        "their own categories, assumptions, interests, and gaps in context. Interpretive standing "
        "depends on the question, relationship, context, and people affected; no leader, elder, "
        "or institution automatically owns the meaning. Respect consent, privacy, sacred or "
        "restricted knowledge, and a person's refusal to disclose.\\n\\n"
        "For example, an outsider might describe a woven pattern as decorative, while community "
        "members explain that it recalls a place, family history, or responsibility. Other members "
        "may understand it differently or regard some details as private. The Guide should report "
        "the accounts actually offered, distinguish shared themes from differences, and label "
        "the outsider's reading as external rather than presenting it as community testimony. "
        "This is a hypothetical example, not a claim about a particular community.\\n\\n"
        "A practical check is to identify each speaker's relationship to the symbol, ask how it "
        "is used and in what circumstances, compare accounts without treating one as definitive, "
        "note missing or dissenting perspectives, and separate testimony, observed practice, "
        "inference, and unknowns. If relevant people have not been consulted, say that the "
        "community-specific meaning has not been established. This is a general interpretive "
        "method, not a formal definition or doctrine attributed to the Living Archive; a claim "
        "about a particular symbol requires permission-appropriate testimony and verified sources."
    )
