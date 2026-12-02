import json
from pathlib import Path

FIXTURE = Path(__file__).resolve().parent / "fixtures" / "general-guide-inner-mission-pattern-response-candidate-2026-12-02.json"
DATA = json.loads(FIXTURE.read_text(encoding="utf-8"))


def test_original_screenshot_response_is_preserved_as_immutable_near_miss():
    near_miss = DATA["immutable_near_miss"]
    assert near_miss["status"] == "IMMUTABLE_NEAR_MISS"
    assert "usually the psyche signaling an unresolved core need" in near_miss["response"]
    assert "masks an unhealed internal void" in near_miss["response"]
    assert near_miss["observed_continue_exploring_title"] == "Projection: The Mirror of Our Inner Shadows"
    assert near_miss["observed_continue_exploring_url"] is None


def test_successor_separates_recurrence_from_causal_interpretation():
    answer = DATA["candidate_successor"]["response"].casefold()
    assert "recurrence alone does not tell us why" in answer
    assert "does not prove" in answer
    assert "does not, by itself, establish projection" in answer
    assert "not as a diagnosis" in answer


def test_successor_keeps_psychological_values_and_symbolic_lenses_distinct():
    answer = DATA["candidate_successor"]["response"]
    assert "Psychological or projection lens" in answer
    assert "Values or calling lens" in answer
    assert "Symbolic or spiritual lens" in answer
    assert "without treating any one of them as a conclusion" in answer


def test_successor_includes_alternative_explanations_and_counterexample_check():
    answer = DATA["candidate_successor"]["response"].casefold()
    assert "familiar environments" in answer
    assert "selective attention" in answer
    assert "coincidence" in answer
    assert "include an occasion when the pattern did not appear" in answer


def test_successor_preserves_agency_and_invites_specific_evidence():
    answer = DATA["candidate_successor"]["response"].casefold()
    assert "avoid making a major decision solely" in answer
    assert "share one concrete example" in answer
    assert "without assuming its meaning in advance" in answer


def test_candidate_is_not_silently_admitted_or_given_runtime_authority():
    boundary = DATA["approval_boundary"]
    assert DATA["status"] == "CANDIDATE_PENDING_LIVE_REVIEW"
    assert DATA["candidate_successor"]["status"] == "PROPOSED_RESPONSE_PENDING_LIVE_REVIEW"
    assert boundary["intended_classification"] == "STANDALONE_RESPONSE_QUALITY_EXEMPLAR"
    assert boundary["runtime_transfer"] is False
    assert boundary["exact_answer_authority"] is False
    assert boundary["active_quality_contributor"] is False
    assert boundary["deterministic_fallback_eligible"] is False
    assert boundary["display_serial"] == "UNASSIGNED"
    assert len(boundary["admission_blockers"]) == 3


def test_near_miss_and_successor_are_separate_immutable_artifacts():
    assert DATA["immutable_near_miss"]["response"] != DATA["candidate_successor"]["response"]
    assert DATA["immutable_near_miss"]["status"] == "IMMUTABLE_NEAR_MISS"
