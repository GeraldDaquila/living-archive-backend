import json
import hashlib
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REGISTRY = ROOT / "docs/qa/gold_star_registry.json"
FIXTURE = ROOT / "tests/fixtures/general-guide-discernment-under-overload-2026-12-08.json"
BENCHMARK_ID = "general-guide-discernment-under-overload-2026-12-08"
QUERY = "How can a person develop discernment under conditions of overload?"
DOORWAY = "https://geralddaquila.com/2026/10/19/truth-in-the-age-of-ai-why-discernment-is-becoming-a-survival-skill/"
SCREENSHOT_SHA = "0fe02d632e85a96828555c33d265797bbd8d5f16f186978b7b6af083c07e83c0"


def normalize(value):
    text = str(value or "").translate(str.maketrans({
        "‐": "-", "‑": "-", "‒": "-", "–": "-", "—": "-", "−": "-",
        "‘": "'", "’": "'", "ʼ": "'", "＇": "'",
    }))
    return re.sub(r"[?.!]+$", "", re.sub(r"\s+", " ", text).strip().casefold()).strip()


def test_discernment_overload_registry_fixture_parity_and_approval():
    registry = json.loads(REGISTRY.read_text(encoding="utf-8"))
    fixture = json.loads(FIXTURE.read_text(encoding="utf-8"))
    record = next(item for item in registry["records"] if item["benchmark_id"] == BENCHMARK_ID)
    assert record["historical_approval_status"] == "USER_APPROVED_GOLD_STANDARD"
    assert record["status"] == "QUALITY_REVOKED_PENDING_REBUILD"
    assert record["quality_adjudication"]["status"] == "FAIL_GOLD_STAR_QUALITY_REVIEW"
    assert record["rating_out_of_10"] is None
    assert record["assistant_assessment_out_of_10"] is None
    assert record["query"] == fixture["question"] == QUERY
    assert record["expected_response"] == fixture["response"]
    assert record["explicit_user_elevation_approval"] is True
    assert record["user_reviewed_response"] is True
    assert record["provenance"]["screenshot_sha256"] == fixture["screenshot_sha256"] == SCREENSHOT_SHA
    assert record["status"] == "QUALITY_REVOKED_PENDING_REBUILD"
    assert record["quality_adjudication"]["status"] == "FAIL_GOLD_STAR_QUALITY_REVIEW"
    assert record["expected_doorway"]["url"] == fixture["doorway"]["url"] == DOORWAY
    assert record["expected_doorway"]["title"] == fixture["doorway"]["title"]
    assert record["provenance"]["live_render_verification"]["wordpress_post_id"] == 57464


def test_standalone_authority_boundary_and_no_serial():
    registry = json.loads(REGISTRY.read_text(encoding="utf-8"))
    record = next(item for item in registry["records"] if item["benchmark_id"] == BENCHMARK_ID)
    capabilities = record["gold_star_capabilities"]
    assert record["runtime_transfer"] is False
    assert capabilities["standalone_response_quality_exemplar"] is True
    assert record["status"] != "USER_APPROVED_GOLD_STANDARD"
    assert capabilities["exact_answer_authority"] is False
    assert capabilities["active_quality_contributor"] is False
    assert capabilities["deterministic_fallback_eligible"] is False
    assert record["numbering_status"] == "UNASSIGNED"
    assert record["question_family_review"]["classification"] == "NEW_QUESTION_FAMILY"
    normalized = normalize(QUERY)
    family_id = "qf-" + hashlib.sha256(normalized.encode("utf-8")).hexdigest()[:16]
    assert record["question_family_review"]["family_id"] == family_id
    # Historical owner approval is preserved, but quality adjudication has
    # revoked current Gold Star standing and runtime authority pending rebuild.
    # The exact-query search must therefore not promote this record as approved.
    approved_same_query = [
        item for item in registry["records"]
        if item.get("status") == "USER_APPROVED_GOLD_STANDARD"
        and normalize(item.get("query")) == normalized
    ]
    assert approved_same_query == []
    assert record["historical_approval_status"] == "USER_APPROVED_GOLD_STANDARD"
    assert record["quality_adjudication"]["status"] == "FAIL_GOLD_STAR_QUALITY_REVIEW"
    assert record["question_family_review"]["related_benchmark_ids"] == []


def test_eight_practices_and_epistemic_note_are_preserved():
    fixture = json.loads(FIXTURE.read_text(encoding="utf-8"))
    response = fixture["response"]
    for phrase in (
        "Create a brief reset routine", "Externalize the overload",
        "Prioritize by impact and urgency", "Apply a “filter question”",
        "Limit input channels", "Practice reflective review",
        "Build a habit of “single-tasking”", "Cultivate curiosity, not judgment, toward overload",
        "separate signal from noise", "No specific Living Archive source directly addresses this exact question",
    ):
        assert phrase in response


def test_canonical_doorway_matches_live_continue_exploring_card():
    fixture = json.loads(FIXTURE.read_text(encoding="utf-8"))
    doorway = fixture["doorway"]
    assert doorway["wordpress_post_id"] == 57464
    assert doorway["status"] == "publish"
    assert doorway["title"] == "Truth in the Age of AI: Why Discernment Is Becoming a Survival Skill"
    assert doorway["url"] == DOORWAY
    assert doorway["card_copy"] == "This resource offers a related perspective on the question you have raised, and a useful next step if you would like to explore the topic further in the Living Archive."
