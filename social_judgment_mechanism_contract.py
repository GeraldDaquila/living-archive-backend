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
