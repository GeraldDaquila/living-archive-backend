"""Bounded mechanism contract for the exact social-judgment influence question.

This is a conservative fail-rejection contract, not semantic certification.
It requires the response to distinguish the four named influences and explain
their judgment-relevant operation plus their interaction. Unfamiliar phrasing may
be rejected for human review; the contract must not claim a pass proves quality.
"""
from __future__ import annotations
import re

VERSION = "1.0"

def requires_social_judgment_mechanism_contract(question: str) -> bool:
    q = re.sub(r"[^a-z0-9]+", " ", str(question or "").casefold()).strip()
    return bool(re.search(
        r"\bhow do fear identity belonging and status influence judgment\b",
        q,
    ))

def evaluate_social_judgment_mechanism_response(response: str) -> dict:
    text = re.sub(r"\s+", " ", str(response or "")).casefold()
    checks = {
        "fear_mechanism_explained": bool(re.search(
            r"\bfear\b.{0,180}\b(?:threat|risk|danger|loss|cost|punish|avoid|silence|dissent|defensive|attention|evidence)\b"
            r"|\b(?:threat|risk|danger|loss|cost|punish|avoid|silence|dissent|defensive)\b.{0,180}\bfear\b", text)),
        "identity_mechanism_explained": bool(re.search(
            r"\bidentity\b.{0,180}\b(?:self|self.image|self.conception|consistent|values|group|belong|defend|interpret|evidence|loyalty)\b"
            r"|\b(?:self.image|self.conception|consistent with|values|loyalty)\b.{0,180}\bidentity\b", text)),
        "belonging_mechanism_explained": bool(re.search(
            r"\bbelonging\b.{0,180}\b(?:accept|exclude|inclusion|rejection|approval|conform|sanction|group|social|membership|fit in)\b"
            r"|\b(?:accept|exclude|inclusion|rejection|approval|conform|sanction|membership|fit in)\b.{0,180}\bbelonging\b", text)),
        "status_mechanism_explained": bool(re.search(
            r"\bstatus\b.{0,180}\b(?:authority|credibility|deference|prestige|rank|influence|weight|trust|discount|voice|power)\b"
            r"|\b(?:authority|credibility|deference|prestige|rank|influence|trust|voice|power)\b.{0,180}\bstatus\b", text)),
        "judgment_effect_named": bool(re.search(
            r"\b(?:judgment|judgement|weigh evidence|interpret evidence|what counts as evidence|credibility|conclusion|decision)\b", text)),
        "interaction_or_reinforcement_explained": bool(re.search(
            r"\b(?:reinforce|reinforcing|interact|interaction|compound|amplify|feed into|cycle|together|mutually|in turn)\b", text)
            and re.search(r"\b(?:fear|identity|belonging|status)\b", text)),
        "boundary_or_countercondition_present": bool(re.search(
            r"\b(?:not always|not inevitably|can also|under some conditions|when evidence|counterexample|may weaken|can reverse|depends on)\b", text)),
    }
    failed = [name for name, passed in checks.items() if not passed]
    return {
        "version": VERSION,
        "status": "fail" if failed else "review_required",
        "checks": checks,
        "failed_checks": failed,
        "semantic_certification": False,
        "note": "All syntactic checks passing still requires substantive human review; this contract cannot certify Gold Star quality."
    }

def social_judgment_recovery_response() -> str:
    """Return a bounded, question-specific explanation for provider-independent recovery.

    This is general explanatory synthesis, not an Archive doctrine or a
    semantic Gold Star certification. It answers the four named influences,
    traces their interaction, and states conditions that can weaken the bias.
    """
    return (
        "Judgment is not only a matter of weighing evidence. It is also shaped by "
        "what feels threatening, consistent with one's identity, socially safe, and authoritative. "
        "Fear makes possible loss, danger, punishment, or rejection more salient. Under threat, "
        "people may attend more to warning signs, interpret ambiguity defensively, avoid dissent, "
        "or favor immediate safety over accuracy. Fear does not automatically make a judgment wrong; "
        "it changes what receives attention and how costly different choices feel.\\n\\n"
        "Identity supplies an interpretive anchor. People often prefer explanations that preserve "
        "their self-understanding, values, or group commitments, and may treat contrary evidence as "
        "an attack on who they are rather than as information about a claim. Belonging adds a social "
        "reward and penalty: agreement can protect acceptance, while disagreement may risk exclusion, "
        "shame, or loss of relationships. As a result, apparent consensus can be mistaken for evidence "
        "even when some people are privately unconvinced.\\n\\n"
        "Status changes whose judgment is trusted and how closely it is examined. Prestige, rank, "
        "expertise, or institutional authority can give a speaker's claims extra weight; low-status "
        "people may be discounted even when their evidence is stronger. Status can also determine "
        "which questions are considered legitimate and which objections are ignored. The effect is "
        "not simply that people follow leaders: status can shape the shared frame through which the "
        "whole group interprets facts.\\n\\n"
        "These influences can reinforce one another. A high-status voice defines the acceptable "
        "interpretation; group identity makes that interpretation feel like loyalty; fear of losing "
        "belonging discourages challenge; and the resulting public agreement further strengthens "
        "the authority of the original voice. This feedback can shift attention, evidence-weighting, "
        "confidence, and willingness to correct a mistake. But it is not inevitable: belonging can "
        "support honest disagreement, authority can be accountable to evidence, and identity can "
        "remain open to revision. Useful checks are to ask what evidence would change the judgment, "
        "whether dissent is safe, whose testimony is being discounted, and whether the same standard "
        "is applied to insiders and outsiders. These are influences on judgment, not proof that any "
        "particular judgment is false."
    )
