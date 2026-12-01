""""Regression tests for shadow-only evidence sufficiency gates."""
import json
from pathlib import Path

from guide_fuzzy_evidence_gates import assess_resource_evidence

FIXTURE = Path(__file__).parent / "fixtures" / "fuzzy_fallback_replay_simulated_cases.json"


def _case(case_id):
    fixture = json.loads(FIXTURE.read_text(encoding="utf-8"))
    return next(case for case in fixture["cases"] if case["case_id"] == case_id)


def _candidate(case, candidate_id):
    return next(item for item in case["candidates"] if item["candidate_id"] == candidate_id)


def test_current_answer_bearing_instructions_beat_title_only_decoy():
    case = _case("sim-exhaustion-title-overlap-decoy")
    good = assess_resource_evidence(case["query"], _candidate(case, "shoreline-current-instructions"))
    decoy = assess_resource_evidence(case["query"], _candidate(case, "shoreline-deadline-decoy"))
    assert good["diagnostic_eligible"] is True
    assert good["form_answer_present"] is True
    assert good["deadline_answer_present"] is True
    assert decoy["diagnostic_eligible"] is False
    assert "requested_form_not_present" in decoy["hard_exclusion_reasons"]
    assert "requested_deadline_not_present" in decoy["hard_exclusion_reasons"]


def test_current_procedure_excludes_superseded_notice():
    case = _case("sim-exhaustion-outdated-procedure")
    current = assess_resource_evidence(case["query"], _candidate(case, "current-permit-guide"))
    stale = assess_resource_evidence(case["query"], _candidate(case, "outdated-permit-notice"))
    assert current["diagnostic_eligible"] is True
    assert stale["diagnostic_eligible"] is False
    assert "stale_or_superseded_for_current_request" in stale["hard_exclusion_reasons"]


def test_case_specific_consultation_record_beats_policy_only_document():
    case = _case("sim-exhaustion-consultation-record-vs-policy-decoy")
    record = assess_resource_evidence(case["query"], _candidate(case, "consultation-record"))
    policy = assess_resource_evidence(case["query"], _candidate(case, "consultation-policy-decoy"))
    assert record["diagnostic_eligible"] is True
    assert record["case_record_present"] is True
    assert policy["diagnostic_eligible"] is False
    assert "general_policy_cannot_establish_case_specific_event" in policy["hard_exclusion_reasons"]


def test_negated_consultation_question_still_requires_case_specific_record():
    case = _case("sim-exhaustion-consultation-record-vs-policy-decoy")
    negated_query = "Were residents not meaningfully consulted before the council approved the redevelopment?"
    record = assess_resource_evidence(negated_query, _candidate(case, "consultation-record"))
    policy = assess_resource_evidence(negated_query, _candidate(case, "consultation-policy-decoy"))
    assert record["diagnostic_eligible"] is True
    assert record["case_record_present"] is True
    assert policy["diagnostic_eligible"] is False
    assert "general_policy_cannot_establish_case_specific_event" in policy["hard_exclusion_reasons"]


def test_insufficient_candidate_set_has_no_answer_bearing_candidate():
    case = _case("sim-exhaustion-no-sufficient-candidate")
    assessments = [
        assess_resource_evidence(case["query"], candidate)
        for candidate in case["candidates"]
    ]
    assert all(item["diagnostic_eligible"] is False for item in assessments)
    assert all("requested_form_not_present" in item["hard_exclusion_reasons"] for item in assessments)
    assert all("requested_deadline_not_present" in item["hard_exclusion_reasons"] for item in assessments)


def test_positive_case_specific_consultation_does_not_get_blocked():
    case = _case("sim-exhaustion-consultation")
    candidate = _candidate(case, "affected-people")
    result = assess_resource_evidence(case["query"], candidate)
    assert result["diagnostic_eligible"] is True
