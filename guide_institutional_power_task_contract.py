"""Bounded task-fit recovery for institutional power questions."""
from __future__ import annotations
import re
from typing import Any

VERSION = "1.0"


def classify_institutional_power_task(question: str) -> str | None:
    q = re.sub(r"\s+", " ", str(question or "")).strip().casefold()
    if not re.search(r"\bpower\b", q):
        return None
    change = (
        re.search(r"\b(?:why|how|what makes|in what ways)\b", q)
        and re.search(r"\b(?:change|changes|shape|shapes|affect|affects|influence|influences|alter|alters)\b", q)
        and re.search(r"\b(?:people|person|leaders?|individuals?)\b", q)
    )
    safeguards = (
        re.search(r"\b(?:institution\w*|organization\w*|governance|boards?|public bodies)\b", q)
        and re.search(r"\b(?:safeguard\w*|constrain|constrains|limit|limits|check|checks|prevent|restrain|oversight)\b", q)
    )
    if change:
        return "power_effects_on_people"
    if safeguards:
        return "institutional_power_safeguards"
    return None


def _recovery(task: str) -> str:
    if task == "power_effects_on_people":
        return (
            "Power can change people because it changes the conditions under which they act: "
            "what they can obtain, whose approval they need, which consequences they face, and "
            "how readily others challenge them. Repeated authority can narrow a leader's exposure "
            "to disagreement. Subordinates may soften bad news, defer to status, or stop raising "
            "objections; the leader then receives less corrective information and may mistake "
            "compliance for agreement. These are risks created by the position and its feedback "
            "environment, not proof that everyone who gains power becomes abusive.\n\n"
            "Institutions can limit those effects by separating important powers, making decisions "
            "traceable, protecting dissent and whistleblowing, disclosing conflicts of interest, "
            "and requiring independent review. Set clear limits on delegated authority, publish "
            "reasons and criteria where appropriate, and provide appeal routes for affected people.\n\n"
            "The practical test is whether someone affected can understand who made a decision, "
            "see its reasons and evidence, challenge an error without retaliation, and obtain "
            "independent review. Safeguards matter when they work even against powerful office-holders "
            "and when failures lead to correction."
        )
    return (
        "Institutions constrain power by ensuring that no office-holder can exercise important "
        "authority without limits, traceable reasons, and independent challenge. A workable system "
        "combines written mandates and limits on delegated authority; separation of decision, "
        "spending, and review powers; recorded decisions with evidence and reasons; conflict-of-"
        "interest disclosure and recusal; protected channels for dissent and complaints; independent "
        "audit or review; and appeal, remedy, and corrective-action procedures.\n\n"
        "Safeguards should be proportionate to impact. Publish criteria and outcomes where lawful "
        "and safe, involve affected people before irreversible decisions, and test whether oversight "
        "bodies can challenge senior leaders in practice. A review process dependent on the "
        "permission of the person being reviewed is not independent.\n\n"
        "Start with one high-impact decision. Map who proposes, approves, implements, records, and "
        "reviews it; identify conflicts and appeal routes; then test a sample of decisions for "
        "compliance and remedy failures. The aim is not to eliminate authority, but to make its "
        "exercise answerable and correctable."
    )


def response_completes_institutional_power_task(task: str, response: str) -> bool:
    text = re.sub(r"\s+", " ", str(response or "")).casefold()
    patterns = {
        "power_effects_on_people": (
            r"\b(?:feedback|disagreement|challenge|compliance)\b",
            r"\b(?:authority|position|power)\b",
            r"\b(?:independent review|separation|oversight|appeal)\b",
            r"\b(?:retaliation|corrective|correction|challenge)\b",
        ),
        "institutional_power_safeguards": (
            r"\b(?:limits|mandates|delegated authority)\b",
            r"\b(?:separation|independent)\b",
            r"\b(?:decision|record|reasons)\b",
            r"\b(?:conflict|recusal)\b",
            r"\b(?:appeal|remedy|corrective action)\b",
        ),
    }.get(task)
    return bool(patterns and all(re.search(p, text) for p in patterns))


def enforce_institutional_power_task_completion(question: str, candidate: dict[str, Any]) -> dict[str, Any]:
    if not isinstance(candidate, dict):
        return candidate
    task = classify_institutional_power_task(question)
    if task is None:
        return candidate
    response = str(candidate.get("response") or candidate.get("answer") or "")
    if response_completes_institutional_power_task(task, response):
        return candidate
    recovery = _recovery(task)
    if not response_completes_institutional_power_task(task, recovery):
        raise RuntimeError("Institutional power recovery failed its own task-fit contract.")
    result = dict(candidate)
    result["response"] = recovery
    if "answer" in result:
        result["answer"] = recovery
    result["institutional_power_task_completion"] = {
        "version": VERSION, "task": task, "status": "deterministic_recovery",
        "source_derived": False, "gold_star_certified": False,
    }
    prior = result.get("response_provenance")
    result["response_provenance"] = {
        **(prior if isinstance(prior, dict) else {}),
        "class": "deterministic_recovery",
        "provider": "bounded_institutional_power_task_contract",
        "model": "deterministic-task-fit-recovery",
        "llm_invoked": False,
    }
    return result


__all__ = ["VERSION", "classify_institutional_power_task",
           "response_completes_institutional_power_task",
           "enforce_institutional_power_task_completion"]
