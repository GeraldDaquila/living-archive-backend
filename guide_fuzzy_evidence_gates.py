"""Deterministic evidence sufficiency gates for shadow-only fallback diagnostics.

This module is diagnostic only. It does not alter runtime candidate retrieval,
eligibility, ranking, response composition, or resource selection.
"""
import re


_STALE = re.compile(
    r"\b(?:archived?|superseded|outdated|obsolete|expired|replaced|withdrawn)\b"
    r"|\b(?:\d+|one|two|three|four|five) years? ago\b",
    re.IGNORECASE,
)
_CURRENT_REQUEST = re.compile(
    r"\b(?:current|currently|this year|today|latest|up[- ]to[- ]date|now)\b",
    re.IGNORECASE,
)
_FORM_REQUEST = re.compile(r"\b(?:which|what|required|exact)?\s*(?:application )?form\b", re.I)
_DEADLINE_REQUEST = re.compile(r"\b(?:deadline|due date|filing date|submit by)\b", re.I)
_FORM_IDENTIFIER = re.compile(
    r"\b(?:form\s+)?[A-Z]{1,5}[- ]?\d{1,5}\b|\bapplication form\b",
    re.I,
)
_DATE_IDENTIFIER = re.compile(
    r"\b(?:jan(?:uary)?|feb(?:ruary)?|mar(?:ch)?|apr(?:il)?|may|jun(?:e)?|"
    r"jul(?:y)?|aug(?:ust)?|sep(?:tember)?|oct(?:ober)?|nov(?:ember)?|"
    r"dec(?:ember)?)[a-z]*\s+\d{1,2}\b|\b\d{4}-\d{2}-\d{2}\b",
    re.I,
)
_ACTUAL_CONSULTATION = re.compile(
    r"\b(?:were|was|did)\b.{0,100}\b(?:consulted|asked|heard|involved)\b"
    r"|\bwhether\b.{0,100}\b(?:consultation|residents|community input)\b",
    re.I,
)
_POLICY_ONLY = re.compile(
    r"\b(?:policy describes|policy explains|policy sets out)\b"
    r"|\bdoes not establish whether\b|\bdoes not show whether\b",
    re.I,
)
_CASE_RECORD = re.compile(
    r"\b(?:record|minutes|meeting log|consultation log)\b"
    r".{0,160}\b(?:residents|community|public)\b"
    r"|\bmeetings? with residents\b",
    re.I,
)


def assess_resource_evidence(query, document):
    """Return hard diagnostic gates and reasons for one candidate resource."""
    if not isinstance(document, dict):
        document = {}
    title = str(document.get("title") or "")
    body = str(document.get("text") or document.get("content") or document.get("excerpt") or "")
    content = title + " " + body
    reasons = []

    freshness_requested = bool(_CURRENT_REQUEST.search(str(query or "")))
    stale_source = bool(_STALE.search(content))
    freshness_eligible = not (freshness_requested and stale_source)
    if not freshness_eligible:
        reasons.append("stale_or_superseded_for_current_request")

    form_requested = bool(_FORM_REQUEST.search(str(query or "")))
    deadline_requested = bool(_DEADLINE_REQUEST.search(str(query or "")))
    form_answer_present = bool(_FORM_IDENTIFIER.search(body))
    deadline_answer_present = bool(_DATE_IDENTIFIER.search(body))
    answerability_eligible = not (
        (form_requested and not form_answer_present)
        or (deadline_requested and not deadline_answer_present)
    )
    if form_requested and not form_answer_present:
        reasons.append("requested_form_not_present")
    if deadline_requested and not deadline_answer_present:
        reasons.append("requested_deadline_not_present")

    actual_consultation_requested = bool(_ACTUAL_CONSULTATION.search(str(query or "")))
    policy_only = bool(_POLICY_ONLY.search(content))
    case_record_present = bool(_CASE_RECORD.search(content))
    case_evidence_eligible = not (
        actual_consultation_requested and policy_only and not case_record_present
    )
    if not case_evidence_eligible:
        reasons.append("general_policy_cannot_establish_case_specific_event")

    return {
        "diagnostic_eligible": bool(
            freshness_eligible and answerability_eligible and case_evidence_eligible
        ),
        "freshness_eligible": freshness_eligible,
        "answerability_eligible": answerability_eligible,
        "case_evidence_eligible": case_evidence_eligible,
        "form_answer_present": form_answer_present,
        "deadline_answer_present": deadline_answer_present,
        "case_record_present": case_record_present,
        "hard_exclusion_reasons": reasons,
    }
