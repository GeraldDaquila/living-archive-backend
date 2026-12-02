"""Bounded guidance for evaluating candidate-lesson transfer across a reasoning family.

This contract distinguishes item-level success from demonstrated generalization.
It does not approve, create, or elevate a lesson or reasoning-family record.
"""
from __future__ import annotations

import re

_VERSION = "1.0"


def is_candidate_lesson_transfer_question(question: str) -> bool:
    """Recognize a candidate lesson that passes its seed item but fails same-family transfer."""
    q = re.sub(r"\s+", " ", str(question or "")).strip().casefold()
    candidate = bool(re.search(r"\b(?:candidate\s+lesson|lesson\s+candidate|candidate\s+exemplar)\b", q))
    seed_success = bool(re.search(
        r"\b(?:pass(?:es|ed|ing)?|succeed(?:s|ed)?|solv(?:e|es|ed))\b.{0,120}\b(?:original|seed|initial)\s+(?:(?:test\s+)?(?:question|item))\b"
        r"|\b(?:original|seed|initial)\s+(?:(?:test\s+)?(?:question|item))\b.{0,120}\b(?:pass(?:es|ed|ing)?|succeed(?:s|ed)?|solv(?:e|es|ed))\b"
        r"|\banswer(?:s|ed)?\s+(?:the\s+)?(?:original|seed|initial)\s+(?:(?:test\s+)?(?:question|item))\s+correctly\b"
        r"|\bcorrectly\s+answer(?:s|ed)?\s+(?:the\s+)?(?:original|seed|initial)\s+(?:(?:test\s+)?(?:question|item))\b",
        q,
    ))
    transfer_failure = bool(re.search(r"\b(?:fail(?:s|ed|ure)?|does\s+not\s+transfer|cannot\s+transfer|does\s+not\s+generalize|does\s+not\s+generalise|cannot\s+generalize|cannot\s+generalise|does\s+not\s+carry\s+over)\b.{0,140}\b(?:unfamiliar|novel|held[- ]out|unseen|different)\b|\b(?:unfamiliar|novel|held[- ]out|unseen|different)\b.{0,140}\b(?:fail(?:s|ed|ure)?|does\s+not\s+transfer|cannot\s+transfer|does\s+not\s+generalize|does\s+not\s+generalise|cannot\s+generalize|cannot\s+generalise)\b", q))
    same_family = bool(re.search(r"\b(?:same|shared|matching)\s+(?:reasoning\s+)?famil(?:y|ies)\b|\bsame\s+reasoning\s+operation\b", q))
    return candidate and seed_success and transfer_failure and same_family


def build_candidate_lesson_transfer_recovery() -> str:
    """Return a complete, source-independent decision rule without implying Archive doctrine."""
    return (
        "Treat this result as item-level success but failed transfer—not as demonstrated mastery. "
        "Passing the original test shows that the candidate can answer that particular question; "
        "it does not establish that the lesson captures the underlying reasoning. Failure on unfamiliar "
        "questions in the same reasoning family is direct evidence that the lesson has not yet generalized.\n\n"
        "Keep the candidate unapproved and ineligible for Gold Star elevation or runtime transfer. "
        "Do not label the reasoning family itself as new merely because the lesson failed. First check "
        "that the original and unfamiliar questions genuinely require the same reasoning operation, "
        "essential inputs, obligations, expected output, and abstention boundary. Then inspect the "
        "failure pattern: the lesson may have memorized surface wording, relied on a cue that disappeared, "
        "omitted an invariant, misunderstood a condition, or claimed more than its evidence supports. "
        "Repair the lesson around the portable reasoning operation and its limits, not around the wording "
        "of the failed examples.\n\n"
        "Retest the repaired candidate on the original question and on a held-out set of unfamiliar "
        "questions that preserve the same reasoning demands while varying wording and context. Include "
        "adjacent-family negative controls to check that the lesson does not overgeneralize. Require "
        "substantive success across the held-out family, correct abstention at its boundary, and no "
        "material regression on the original item. If it still fails, narrow or redesign the lesson and "
        "repeat the evaluation; if the underlying operation truly differs, revise the family analysis "
        "using structural evidence rather than topic resemblance. Only after the repair passes its "
        "pre-registered tests, is reviewed in its actual visitor-facing state, and receives explicit "
        "approval may it be considered for Gold Star elevation. This is a general evaluation rule, not "
        "a claim that a particular Living Archive source establishes the result. "
        "Make the evaluation reproducible: preregister the cases and expected outcomes before testing; "
        "retain the near-miss artifact unchanged; record each case ID, expected operation, observed "
        "outcome, and evidence reference. Require at least five held-out same-family cases with at "
        "least a 90% pass rate, at least two boundary cases with correct abstention, and at least "
        "three adjacent-family negative controls with no false acceptance. The original seed item "
        "must still pass. Review the repaired lesson in its actual visitor-facing state and retain "
        "that review as evidence. Passing these gates makes the lesson eligible for explicit Gold Star "
        "adjudication; it does not itself approve or register the award."
    )


def contract_snapshot() -> dict:
    return {
        "version": _VERSION,
        "task_family": "candidate_lesson_transfer_generalization",
        "seed_item_success_is_mastery": False,
        "same_family_transfer_required": True,
        "adjacent_family_negative_controls_required": True,
        "automatic_gold_star_elevation": False,
        "explicit_approval_required": True,
        "minimum_held_out_same_family_cases": 5,
        "minimum_same_family_pass_rate": 0.90,
        "minimum_boundary_abstention_cases": 2,
        "minimum_adjacent_family_negative_controls": 3,
        "preregistration_required": True,
        "evidence_record_required": True,
        "visitor_facing_review_required": True,
    }
