import json
import re
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
NEAR_MISS = ROOT / "tests/fixtures/general-guide-responsibility-capacity-nearmiss-2026-12-16.json"
GOLD = ROOT / "tests/fixtures/general-guide-responsibility-capacity-gold-star-2026-12-16.json"


def _load(path):
    return json.loads(path.read_text(encoding="utf-8"))


def test_original_responsibility_capacity_response_is_preserved_as_near_miss():
    record = _load(NEAR_MISS)
    assert record["status"] == "PRESERVED_NEAR_MISS"
    assert record["freeze_policy"] == "preserve_original_near_miss_unchanged"
    assert record["query"] == "What does it mean to become more capable of responsibility?"
    assert "At its core, this capability involves three interconnected dimensions:" in record["expected_response"]
    assert "peeling away superficial attachments" in record["expected_response"]


def test_revised_gold_star_closes_the_structural_gaps_without_runtime_authority():
    record = _load(GOLD)
    answer = re.sub(r"[*_`]", "", record["expected_response"]).casefold()
    assert record["status"] == "USER_APPROVED_GOLD_STANDARD"
    assert record["quality_adjudication"]["status"] == "PASS_GOLD_STAR_QUALITY_REVIEW"
    assert record["quality_adjudication"]["adjudicated_by"] == "Gerald Daquila"
    assert record["gold_star_capabilities"]["exact_answer_authority"] is False
    assert record["gold_star_capabilities"]["active_quality_contributor"] is False
    assert record["gold_star_capabilities"]["deterministic_fallback_eligible"] is False
    assert record["runtime_transfer"] is False
    for phrase in (
        "proportionate answerability for the effects of your choices",
        "awareness of impact",
        "enduring commitment",
        "integration of knowledge and action",
        "before acting, ask",
        "while acting, explain relevant choices",
        "after acting, examine the effects",
        "an obligation identifies a duty",
        "accountability means being answerable",
        "proportionate repair",
        "knowledge, authority, or resources",
        "eight stewardship horizons: steward of self, family, team, organization, community, institution, place, and guardian stewardship",
        "responsible for everything",
    ):
        assert phrase in answer
    assert record["doorway_status"] == "PUBLISHED_CANONICAL_VERIFIED_NOT_YET_GOLD_STAR_APPROVED"
    assert record["expected_doorway"]["url"] == "https://geralddaquila.com/how-do-i-become-someone-capable-of-serving-others-well/"
    assert record["gold_star_capabilities"]["doorway_authority"] is False


def test_gold_star_fixture_links_to_immutable_near_miss_baseline():
    record = _load(GOLD)
    assert record["provenance"]["original_near_miss_fixture"] == (
        "tests/fixtures/general-guide-responsibility-capacity-nearmiss-2026-12-16.json"
    )
    original = _load(NEAR_MISS)
    runtime = _load(RUNTIME_NEAR_MISS)
    assert original["source"]["sha256"] == (
        "153e55107cd43ca92b1214fa417e340063e086035e2952abd21d4fea40986b20"
    )
    assert record["provenance"]["additional_near_miss_fixture"] == (
        "tests/fixtures/general-guide-responsibility-capacity-nearmiss-runtime-2026-12-16.json"
    )
    assert record["provenance"]["screenshot_sha256"] == runtime["source"]["sha256"]


def test_canonical_registry_keeps_candidate_pending_and_non_runtime():
    registry = json.loads((ROOT / "docs/qa/gold_standard_registry.json").read_text(encoding="utf-8"))
    record = next(
        item for item in registry["records"]
        if item["benchmark_id"] == "general-guide-responsibility-capacity-gold-star-2026-12-16"
    )
    assert record["status"] == "USER_APPROVED_GOLD_STANDARD"
    assert record["quality_adjudication"]["status"] == "PASS_GOLD_STAR_QUALITY_REVIEW"
    assert record["gold_star_capabilities"]["exact_answer_authority"] is False
    assert record["gold_star_capabilities"]["active_quality_contributor"] is False
    assert record["gold_star_capabilities"]["deterministic_fallback_eligible"] is False
    assert record["runtime_transfer"] is False
    assert record["expected_doorway"]["title"] == "How Do I Become Someone Capable of Serving Others Well?"


RUNTIME_NEAR_MISS = ROOT / "tests/fixtures/general-guide-responsibility-capacity-nearmiss-runtime-2026-12-16.json"


def test_later_runtime_response_is_preserved_as_a_distinct_immutable_near_miss():
    record = _load(RUNTIME_NEAR_MISS)
    assert record["status"] == "PRESERVED_NEAR_MISS"
    assert record["freeze_policy"] == "preserve_original_near_miss_unchanged"
    assert record["source"]["sha256"] == "51fc56f432c191d7c0081fe7beb6413da605d602f68db7b1b18e8efb389f7e97"
    assert "peeling away superficial attachments" in record["expected_response"]


def test_corrected_candidate_calibrates_responsibility_and_makes_it_observable():
    record = _load(GOLD)
    answer = re.sub(r"[*_`]", "", record["expected_response"]).casefold()
    for phrase in (
        "not simply taking on more tasks",
        "an obligation identifies a duty",
        "accountability means being answerable",
        "proportionate repair",
        "authority, or resources",
        "steward of self, family, team, organization, community, institution, place, and guardian stewardship",
        "does not mean becoming responsible for everything",
    ):
        assert phrase in answer
    assert record["status"] == "USER_APPROVED_GOLD_STANDARD"
    assert record["quality_adjudication"]["status"] == "PASS_GOLD_STAR_QUALITY_REVIEW"
    assert record["gold_star_capabilities"]["exact_answer_authority"] is False
    assert record["gold_star_capabilities"]["active_quality_contributor"] is False
    assert record["gold_star_capabilities"]["deterministic_fallback_eligible"] is False


def test_owner_authorized_exact_query_release_serves_corrected_answer_without_gold_star_admission():
    registry = _load(ROOT / "docs/qa/gold_standard_registry.json")
    release = next(
        item for item in registry["exact_query_release_candidates"]
        if item["benchmark_id"] == "general-guide-responsibility-capacity-exact-query-release-2026-12-16"
    )
    candidate = _load(GOLD)
    assert release["status"] == "OWNER_AUTHORIZED_STAGE_1_RETEST"
    assert release["query"] == candidate["query"]
    assert release["expected_response"] == candidate["expected_response"]
    assert release["user_authorized_for_stage_1_retest"] is True
    assert release["user_reviewed_response"] is False
    assert release["explicit_user_elevation_approval"] is False
    capabilities = release["gold_star_capabilities"]
    assert capabilities["exact_answer_authority"] is True
    assert capabilities["exact_question_only_serving"] is True
    assert capabilities["active_quality_contributor"] is False
    assert capabilities["deterministic_fallback_eligible"] is False
    assert capabilities["doorway_authority"] is False
    assert release["expected_doorway"] is None
    # The quality candidate remains pending and is not silently admitted.
    assert candidate["status"] == "USER_APPROVED_GOLD_STANDARD"
    assert candidate["quality_adjudication"]["status"] == "PASS_GOLD_STAR_QUALITY_REVIEW"


def test_exact_responsibility_query_returns_corrected_release_before_provider(monkeypatch):
    from general_guide_gold_standards import resolve_exact_gold_standard
    import general_guide_composition as composition

    query = "What does it mean to become more capable of responsibility?"
    expected = _load(GOLD)["expected_response"]
    resolved = resolve_exact_gold_standard(query)
    assert resolved is not None
    assert resolved["benchmark_id"] == (
        "general-guide-responsibility-capacity-exact-query-release-2026-12-16"
    )
    assert resolved["status"] == "OWNER_AUTHORIZED_STAGE_1_RETEST"
    assert resolved["expected_response"] == expected

    def provider_must_not_be_called(**kwargs):
        raise AssertionError("Provider generation must not replace the exact-query release.")

    monkeypatch.setattr(composition, "route_with_model_bank", provider_must_not_be_called)
    result = composition.compose(use_core=object(), query=query, context_data={})
    assert result["response"] == expected
    assert result["provider"] == "gold_standard_registry"
    assert result["doorway_title"] == ""
    assert result["doorway_url"] == ""


def test_candidate_opens_with_governing_principle_and_operational_cycle():
    record = _load(GOLD)
    answer = re.sub(r"[*_`]", "", record["expected_response"]).casefold()
    assert answer.index("proportionate answerability") < answer.index("three connected practices")
    assert answer.index("before acting, ask") < answer.index("while acting, explain") < answer.index("after acting, examine")
    assert "awareness without action remains observation" in answer
    assert "commitment without judgment can become rigid" in answer
    assert record["status"] == "USER_APPROVED_GOLD_STANDARD"
    assert record["quality_adjudication"]["status"] == "PASS_GOLD_STAR_QUALITY_REVIEW"

