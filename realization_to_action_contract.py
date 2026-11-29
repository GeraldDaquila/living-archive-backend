"""Question-scoped contract for translating a realization into observable conduct."""

import re
from typing import Any


VERSION = "1.0"


def _normalized(value: Any) -> str:
    return re.sub(r"\s+", " ", str(value or "")).strip().casefold()


def is_realization_to_action_question(question: str) -> bool:
    """Match only reflective realization questions asking for next-day conduct."""
    q = _normalized(question)
    realization = bool(re.search(r"\b(?:realization|realisation|insight)\b", q))
    near_term = bool(re.search(r"\b(?:tomorrow|next day|next morning)\b", q))
    conduct = bool(re.search(r"\b(?:behavio[u]?r|conduct|actions?)\b", q))
    domains = all(
        re.search(pattern, q)
        for pattern in (
            r"\bpeople\b",
            r"\bmoney\b",
            r"\btime\b",
            r"\btruth\b",
        )
    )
    return realization and near_term and conduct and domains


def build_realization_to_action_instruction(question: str) -> str:
    if not is_realization_to_action_question(question):
        return ""
    return (
        "REALIZATION-TO-ACTION DISCERNMENT (question-scoped): Treat the realization as a "
        "possible change in orientation, not proof that behavior will automatically change. "
        "Connect people, money, time, and truth through one explicit decision principle. "
        "Give at least one concrete, observable next-day behavior in each requested domain; "
        "avoid vague predictions such as merely becoming more intentional. Include a small "
        "way to record or review what was actually done, and distinguish one day's evidence "
        "from proof of lasting transformation. Preserve agency and uncertainty. This is "
        "general reflective reasoning, not a diagnostic test or a doctrine attributed to "
        "the Living Archive."
    )


def evaluate_realization_to_action_response(question: str, response: str) -> dict:
    """Check integration, concrete conduct, and a proportionate observation test."""
    applies = is_realization_to_action_question(question)
    if not applies:
        return {"applies": False, "passed": True, "version": VERSION, "missing": []}

    text = _normalized(response)
    checks = {
        "people_behavior": bool(re.search(
            r"\b(?:listen|ask|reply|respond|conversation|interrupt|hear)\w*\b", text
        )),
        "money_behavior": bool(re.search(
            r"\b(?:spend|spending|purchase|buy|budget|wait before buying|delay the purchase)\b",
            text,
        )),
        "time_behavior": bool(re.search(
            r"\b(?:protect|schedule|calendar|decline|renegotiate|commitment|time block|priority)\w*\b",
            text,
        )),
        "truth_behavior": bool(re.search(
            r"\b(?:truth|uncertaint\w*|evidence|admit|correct|verify|distinguish what you know)\b",
            text,
        )),
        "integrating_principle": bool(re.search(
            r"\b(?:one shared rule|same decision rule|one underlying practice|"
            r"same underlying principle|single principle|common practice|"
            r"one shift from automatic reaction to deliberate)\b",
            text,
        )),
        "next_day_experiment": bool(re.search(
            r"\b(?:tomorrow|next day|next morning)\b.{0,120}\b"
            r"(?:try|choose|test|practice|pause|protect|schedule|decline|write|record)\b",
            text,
        )),
        "observable_review": bool(re.search(
            r"\b(?:record|write down|note|track|review|at day['’]s end|end of day|"
            r"compare what you intended)\b",
            text,
        )),
        "proportionate_claim": bool(re.search(
            r"\b(?:a single day cannot prove|one day cannot prove|does not prove|"
            r"cannot prove|does not guarantee|not proof of|not a guarantee of)\b",
            text,
        )),
    }
    missing = [name for name, passed in checks.items() if not passed]
    return {
        "applies": True,
        "passed": not missing,
        "version": VERSION,
        "checks": checks,
        "missing": missing,
    }


def build_realization_to_action_recovery() -> str:
    """Provide a bounded, observable answer without claiming guaranteed transformation."""
    return (
        "A realization becomes visible not because the feeling is intense, but because it "
        "changes the rule you use when choosing. Tomorrow, try one shared rule: pause before "
        "you respond, spend, commit your time, or state something as true; ask what is "
        "actually known, who is affected, and what deserves your attention. Then choose the "
        "smallest action that follows from the answer.\n\n"
        "With people, listen through the other person's full account before replying; ask "
        "one genuine question instead of preparing a rebuttal. With money, pause before a "
        "nonessential purchase and check whether it serves a considered priority or only an "
        "immediate mood. With time, protect one block for what matters and decline or "
        "renegotiate one commitment that does not fit, rather than treating every request "
        "as equally urgent. With truth, separate what you know from what you assume; if you "
        "discover an error, say so and correct it plainly.\n\n"
        "These are not four separate self-improvement projects. They express one shift: "
        "from automatic reaction to deliberate, accountable attention. To make the change "
        "observable, note one moment in each area where you paused and chose differently, "
        "then review the notes at day's end. A single day cannot prove lasting "
        "transformation; it can show whether the realization has begun to shape conduct."
    )
