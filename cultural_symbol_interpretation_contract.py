"""Question-scoped contract for distinguishing community-held cultural meaning from outsider interpretation.

This is an interpretive discipline, not a claim that communities are internally unanimous
or that any single member automatically speaks for everyone.
"""
from __future__ import annotations

import re
from typing import Any


QUESTION_PATTERN = re.compile(
    r"(?=.*\\b(?:cultural|community|shared)\\b)"
    r"(?=.*\\b(?:symbol|symbols|meaning|interpretation)\\b)"
    r"(?=.*\\b(?:outsider|external|community|members)\\b).*",
    re.I | re.S,
)


def is_cultural_symbol_interpretation_question(question: str) -> bool:
    q = " ".join(str(question or "").split())
    return bool(QUESTION_PATTERN.search(q) and re.search(
        r"\\b(?:how|should|distinguish|difference|interpret|meaning)\\b", q, re.I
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
        "community_accounts": bool(re.search(r"\\b(?:community|members|people)\\b.{0,220}\\b(?:accounts|say|describe|explain|testimony|asked)\\b", text)),
        "lived_practice_and_context": bool(re.search(r"\\b(?:practice|used|use|ceremon|everyday|ordinary|context|history)\\b", text)),
        "internal_plurality": bool(re.search(r"\\b(?:disagreement|different|plural|variation|not unanimous|not a single voice|differ across)\\b", text)),
        "outsider_standpoint": bool(re.search(r"\\boutsider\\b.{0,240}\\b(?:interpretation|reading|assumption|standpoint|provisional|hypothesis)\\b", text)),
        "situated_interpretive_authority": bool(re.search(r"\\b(?:authority|standing|entitled|permission|consent)\\b", text)),
        "non_unanimity_guard": bool(re.search(r"\\b(?:not unanimous|not a single voice|do not assume.*(?:consensus|unanimity)|without assuming.*(?:consensus|unanimity))\\b", text)),
        "concrete_example": bool(re.search(r"\\b(?:for example|for instance|imagine|suppose)\\b", text)),
        "evidence_method": bool(re.search(r"\\b(?:testimony|accounts|evidence|ask|compare)\\b", text)),
        "archive_provenance_boundary": bool(re.search(r"\\b(?:not.*(?:formal definition|doctrine)|without.*(?:verified|source)|general interpretive method|verified source)\\b", text)),
    }
    failures = [name for name, passed in checks.items() if not passed]
    return {"applicable": True, "passed": not failures, "checks": checks, "failures": failures}
