"""Task-completion contracts for practical Guide questions.

These bounded recoveries address the requested task shape when a provider or
cached candidate is coherent but does not actually perform the requested work.
They are general guidance, not Living Archive source claims or Gold Star evidence.
"""
from __future__ import annotations

import re
from typing import Any


def classify_practical_task(question: str) -> str | None:
    q = re.sub(r"\s+", " ", str(question or "")).casefold()
    if not q:
        return None
    if (
        re.search(r"\b(?:leader|manager|director|executive|board member)\b", q)
        and re.search(r"\b(?:repeatedly|continues to|keeps|refuses|ignores|fails to)\b", q)
        and re.search(r"\b(?:accountab|procedure|corrective action|follow through|comply|remedy)\w*\b", q)
    ):
        return "enforcement"
    if (
        re.search(r"\b(?:measure|metrics?|indicators?|evaluate|know whether|how would we know|working|effective)\b", q)
        and re.search(r"\b(?:accountab|mechanism|process|organization|decision|governance)\w*\b", q)
    ):
        return "measurement"
    if (
        re.search(r"\b(?:framework|plan|roadmap|implement|put .* into practice)\b", q)
        and re.search(r"\b(?:\d+\s*[- ]?day|weeks?|month|timeline|schedule|small organization|nonprofit|team)\b", q)
    ):
        return "implementation_plan"
    if (
        re.search(r"\b(?:concrete example|give me an example|show me an example|for example)\b", q)
        and re.search(r"\b(?:nonprofit|small organization|small team|organization|without .* bureaucracy)\b", q)
    ):
        return "concrete_example"
    return None


def _enforcement_answer() -> str:
    return (
        "Treat repeated non-compliance as a governance issue, not as a request for another informal promise. "
        "First, document the unmet requirement, the decision or remedy affected, prior notices, and the evidence. "
        "Give the leader written notice of the concern and a fair opportunity to respond; protect complainants and witnesses from retaliation. "
        "Have an independent person or committee review the facts, disclose conflicts, and make findings against the organization's own rules. "
        "If the breach is confirmed, apply the pre-agreed consequences proportionately: a corrective-action deadline, closer oversight, removal from the affected decision, suspension of delegated authority, or a formal disciplinary process. "
        "For serious or repeated breaches, use the board or other authorized independent body to consider removal from the role, subject to the organization's governing documents and applicable law. "
        "Record the finding, decision, responsible owner, remedy, and review date, then verify completion. Do not let the person under review control the investigation or appeal. "
        "If the organization has no independent route or enforceable consequence, that is itself a governance gap that should be corrected before the next dispute."
    )


def _measurement_answer() -> str:
    return (
        "Measure whether the process changes decisions and outcomes, not simply whether policies exist. Establish a baseline, assign an owner, and review a small dashboard quarterly. For a small organization, five indicators are usually enough:\n\n"
        "1. Decision-record completeness: percentage of consequential decisions with documented reasons, affected-party input, conflicts, an owner, and a review date.\n"
        "2. Follow-through: percentage of agreed actions completed by their deadline, plus the number overdue and their age.\n"
        "3. Voice and safety: whether affected people know how to raise concerns, feel safe doing so, and receive acknowledgment without retaliation. Use an anonymous pulse check and protect small-group confidentiality.\n"
        "4. Remedy effectiveness: percentage of substantiated concerns with a completed remedy, and whether the affected people confirm that the remedy addressed the harm.\n"
        "5. Recurrence: number of similar issues recurring after corrective action. A falling recurrence rate can indicate learning; a sudden fall in reports alone may instead indicate fear or loss of trust.\n\n"
        "Review the numbers alongside a few anonymized case notes. The board or delegated oversight group should name an owner for each gap, set a deadline, and publish a short internal action summary. Do not reward low complaint counts or treat a target as proof of ethical conduct."
    )


def _concrete_example_answer() -> str:
    return (
        "Consider a 20-person nonprofit deciding whether to redirect part of its limited program budget. It does not need a new department or a lengthy approval manual. It can use a one-page decision record and a 30-minute review.\n\n"
        "The program lead writes down the decision, the budget constraint, the people affected, two realistic options, and the likely consequences. Before deciding, the lead asks two staff members and a small, representative group of service users for input. Anyone with a financial or personal conflict declares it and does not take part in the decision.\n\n"
        "The board or its delegated committee checks that the agreed criteria were applied, records the reason for the choice, and names one person responsible for implementation by a stated date. The decision record is stored with the meeting minutes. After 30 days, the owner reports what happened and asks affected participants whether the change caused an unintended problem. If it did, the committee records a corrective action and review date.\n\n"
        "Start with decisions that affect people or significant resources; routine low-impact choices can remain with the responsible staff member. This keeps the process proportionate while making consequential decisions visible and challengeable."
    )


def _implementation_plan_answer() -> str:
    return (
        "A 20-person organization can start with a lightweight 30-day framework. Use one shared decision register, one reporting route, and a named oversight owner rather than creating a new bureaucracy.\n\n"
        "**Days 1–7 — Agree the rules.** The board names an accountable sponsor and an independent contact for concerns. Select three decision types that most affect people or resources. Agree simple criteria: who is affected, what evidence is needed, conflicts to disclose, who decides, and how a decision can be challenged. Deliverable: a two-page protocol and named owners.\n\n"
        "**Days 8–14 — Put the tools in place.** Create a one-page decision record and a simple register with fields for decision, affected people, options, reasons, conflict disclosures, owner, deadline, and review date. Publish a confidential reporting route and anti-retaliation rule. Deliverable: usable templates and a communicated reporting channel.\n\n"
        "**Days 15–21 — Pilot two decisions.** Apply the protocol to two real, consequential decisions. Invite affected people to contribute before the decision, record how their input was considered, and disclose any conflicts. Deliverable: two completed records and a short list of friction points.\n\n"
        "**Days 22–30 — Review and correct.** Ask participants whether the process was understandable and safe. Check whether decisions had reasons, owners, deadlines, and follow-through. Fix unclear responsibilities, inaccessible reporting, or disproportionate steps. The board reviews the pilot and schedules a quarterly check. Deliverable: a one-page review, corrective actions, and the next review date.\n\n"
        "Keep the first version deliberately small. Expand it only when the pilot shows a real gap; the aim is traceable, contestable decisions, not paperwork for its own sake."
    )


_RECOVERIES = {
    "enforcement": _enforcement_answer,
    "measurement": _measurement_answer,
    "concrete_example": _concrete_example_answer,
    "implementation_plan": _implementation_plan_answer,
}


def task_completion_markers(task: str) -> tuple[str, ...]:
    if task == "enforcement":
        return ("independent", "opportunity to respond", "conflict", "consequence", "review", "remedy")
    if task == "measurement":
        return ("baseline", "indicator", "owner", "review", "outcome")
    if task == "concrete_example":
        return ("nonprofit", "affected", "decision", "owner", "review")
    if task == "implementation_plan":
        return ("days 1", "days 8", "days 15", "days 22", "deliverable", "owner")
    return ()


def response_completes_task(task: str, response: str) -> bool:
    text = re.sub(r"\s+", " ", str(response or "")).casefold()
    markers = task_completion_markers(task)
    if not text or not markers:
        return False
    return sum(marker in text for marker in markers) >= (4 if task in {"enforcement", "measurement"} else 4)


def enforce_practical_task_completion(question: str, candidate: dict[str, Any]) -> dict[str, Any]:
    if not isinstance(candidate, dict):
        return candidate
    task = classify_practical_task(question)
    if task is None:
        return candidate
    response = str(candidate.get("response") or candidate.get("answer") or "")
    if response_completes_task(task, response):
        return candidate
    recovered = _RECOVERIES[task]()
    if not response_completes_task(task, recovered):
        raise RuntimeError(f"Practical task recovery failed its own contract: {task}")
    finalized = dict(candidate)
    finalized["response"] = recovered
    if "answer" in finalized:
        finalized["answer"] = recovered
    # This is a general deterministic answer, not a claim derived from retrieved
    # Living Archive passages. Remove stale source-bound metadata from the rejected
    # candidate so the Gold Star floor evaluates the recovery on its actual basis.
    for key in ("answer_basis", "evidence", "evidence_validation", "claim_support"):
        finalized.pop(key, None)
    finalized["response_provenance"] = {
        "class": "deterministic_recovery",
        "provider": "guide_practical_task_completion_contract",
        "model": f"bounded-practical-task-completion-{task}-v1",
        "llm_invoked": bool(response),
        "llm_candidate_admitted": False,
        "quality_floor_policy": "gold-star-v2-practical-task-completion",
    }
    finalized["practical_task_completion"] = {
        "status": "deterministic_task_fit_recovery",
        "task": task,
        "source_derived": False,
        "gold_star_certified": False,
    }
    finalized["visitor_transport_recovery"] = {
        "status": "recovered",
        "answer_recovered": True,
        "recovery_kind": f"practical_task_completion_{task}",
        "http_status_restored": False,
    }
    return finalized
