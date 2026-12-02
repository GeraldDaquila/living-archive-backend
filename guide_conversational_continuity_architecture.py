"""Answer contract for questions about USE's conversational continuity architecture.

The contract explains how supplied conversation history supports reference
resolution while canonical Archive retrieval remains the authority for claims.
It is deliberately narrow and does not assert cross-session memory.
"""
from __future__ import annotations

import re
from typing import Any, Dict, Optional


def is_guide_conversational_continuity_architecture_question(question: str) -> bool:
    text = str(question or "").strip()
    if not text:
        return False
    system = bool(re.search(r"\b(?:USE|the Guide|Guide)\b", text, re.I))
    continuity = bool(re.search(
        r"\b(?:conversational context|conversation(?:al)? history|prior discussion|prior conversation|previous discussion|follow[- ]?up|continuity|thread|earlier doorway)\b",
        text, re.I,
    ))
    evidence = bool(re.search(
        r"\b(?:archive sources?|sources?|evidence|proof|re-?evaluat\w*|re-?validat\w*|verify|retriev\w*)\b",
        text, re.I,
    ))
    architecture = bool(re.search(
        r"\b(?:how should|how can|how does|what should|design|architecture|preserv\w*|maintain\w*)\b",
        text, re.I,
    ))
    return system and continuity and evidence and architecture


def recovery_response(question: str) -> Optional[Dict[str, Any]]:
    """Return a task-complete, provider-independent architecture explanation."""
    if not is_guide_conversational_continuity_architecture_question(question):
        return None

    response = (
        "USE should preserve **the thread of the conversation without carrying "
        "forward the authority of an old answer**. Treat conversational continuity "
        "and source verification as two linked but separate operations.\n\n"
        "**1. Preserve bounded context.** Use the recent turns actually supplied "
        "with the request to resolve phrases such as “that source,” “the previous "
        "point,” or “the doorway.” Retain the visitor’s stated topic, the relevant "
        "distinctions already established, the identity of sources previously "
        "discussed, and the prior doorway as navigation context. Do not make the "
        "visitor repeat information that is present. Do not claim access to turns "
        "that were not supplied or persistent memory across sessions.\n\n"
        "**2. Make the new question primary.** Interpret what the visitor is asking "
        "now. Check whether the claim, scope, domain, time frame, or evidentiary "
        "standard has changed. Carry forward only premises that remain relevant; "
        "correct or qualify them when the new question or evidence requires it.\n\n"
        "**3. Re-evaluate the Archive evidence for this turn.** Retrieve canonical "
        "source material relevant to the current question. A previous Guide answer "
        "is conversation history, not evidence. A source mentioned earlier may be "
        "used again only when its identity and relevant content are available and "
        "it still supports the present claim; otherwise retrieve and verify it "
        "again. Keep three things distinct: what an identified source directly "
        "states, what the Guide synthesizes across sources, and what remains "
        "interpretation or inference. Never invent a title, quotation, URL, or "
        "source attribution.\n\n"
        "**4. Reassess the doorway independently.** Treat the earlier Continue "
        "Exploring link as a lead, not an entitlement to repeat it. Check that the "
        "destination is public, verified, and materially useful for the current "
        "follow-up. Keep it only when it advances the visitor’s inquiry; otherwise "
        "omit it.\n\n"
        "The governing rule is: **remember enough to understand what the visitor "
        "means; retrieve and verify enough to justify what USE now says.** "
        "Continuity belongs to the conversation. Evidentiary authority belongs "
        "to the current, identifiable sources."
    )
    doorway = {
        "title": "The Living Archive Navigator: Volume III – Knowledge & Sensemaking",
        "url": "https://geralddaquila.com/the-living-archive-navigator-volume-iii/",
        "rationale": (
            "This Navigator offers curated Reference Maps, Guide Notes, and reading "
            "pathways for understanding how knowledge, inquiry, discernment, and "
            "sensemaking connect across the Living Archive."
        ),
    }
    return {
        "response": response,
        "doorway_title": doorway["title"],
        "doorway_url": doorway["url"],
        "doorway_rationale": doorway["rationale"],
        "recommendation": doorway,
        "canonical_doorway": doorway,
        "response_shape": "explanatory",
        "provider": "guide_conversational_continuity_architecture",
        "model": "deterministic-task-contract",
        "processing": "task_specific_architecture_recovery",
        "answer_basis": {
            "kind": "system_method_explanation",
            "label": "Bounded conversation context and fresh canonical source review",
            "explanation": (
                "This explains the Guide's intended method. It does not claim that "
                "a previous answer or an uninspected Archive source proves a factual "
                "or Archive-specific proposition."
            ),
        },
    }
