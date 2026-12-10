import json
import hashlib
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REGISTRY = ROOT / "docs" / "qa" / "gold_star_registry.json"
FIXTURE = ROOT / "tests" / "fixtures" / "general-guide-constitutional-reasoning-institutional-resilience-gold-star-2026-12-08.json"
BENCHMARK_ID = "general-guide-constitutional-reasoning-institutional-resilience-2026-12-08"
QUERY = "What does constitutional reasoning contribute to institutional resilience?"
DOORWAY = "https://geralddaquila.com/institutional-cornerstones-2/"


def normalize(value):
    text = str(value or "").translate(str.maketrans({
        "‐": "-", "‑": "-", "‒": "-", "–": "-", "—": "-", "−": "-",
        "‘": "'", "’": "'", "ʼ": "'", "＇": "'",
    }))
    return re.sub(r"[?.!]+$", "", re.sub(r"\\s+", " ", text).strip().casefold()).strip()


def test_constitutional_resilience_gold_star_registry_fixture_parity():
    registry = json.loads(REGISTRY.read_text(encoding="utf-8"))
    fixture = json.loads(FIXTURE.read_text(encoding="utf-8"))
    record = next(item for item in registry["records"] if item["benchmark_id"] == BENCHMARK_ID)
    assert record["status"] == "USER_APPROVED_GOLD_STANDARD"
    assert record["query"] == fixture["question"] == QUERY
    assert record["expected_response"] == fixture["response"]
    assert record["expected_doorway"]["url"] == fixture["doorway"]["url"] == DOORWAY
    assert record["expected_doorway"]["title"] == fixture["doorway"]["title"] == "Institutional Cornerstones"
    assert record["provenance"]["screenshot_sha256"] == fixture["screenshot_sha256"]
    assert record["user_reviewed_response"] is True
    assert record["explicit_user_elevation_approval"] is True


def test_constitutional_resilience_exemplar_is_bounded_and_non_runtime():
    registry = json.loads(REGISTRY.read_text(encoding="utf-8"))
    record = next(item for item in registry["records"] if item["benchmark_id"] == BENCHMARK_ID)
    capabilities = record["gold_star_capabilities"]
    assert record["runtime_transfer"] is False
    assert capabilities["standalone_response_quality_exemplar"] is True
    assert capabilities["exact_answer_authority"] is False
    assert capabilities["active_quality_contributor"] is False
    assert capabilities["deterministic_fallback_eligible"] is False
    assert record["numbering_status"] == "UNASSIGNED"
    assert record["question_family_review"]["classification"] == "NEW_QUESTION_FAMILY"
    normalized = normalize(QUERY)
    family_id = "qf-" + hashlib.sha256(normalized.encode("utf-8")).hexdigest()[:16]
    assert record["question_family_review"]["family_id"] == family_id
    approved_same_query = [
        item for item in registry["records"]
        if item.get("status") == "USER_APPROVED_GOLD_STANDARD"
        and normalize(item.get("query")) == normalized
    ]
    assert len(approved_same_query) == 1
    assert record["question_family_review"]["related_benchmark_ids"] == []


def test_constitutional_resilience_answer_contains_five_distinct_mechanisms_and_synthesis():
    fixture = json.loads(FIXTURE.read_text(encoding="utf-8"))
    response = fixture["response"]
    for mechanism in (
        "Stability through shared expectations",
        "Conflict-resolution mechanisms",
        "Adaptability with safeguards",
        "Legitimacy and trust infrastructure",
        "Governance architecture",
    ):
        assert mechanism in response
    assert "structural scaffolding" in response
    assert "shocks, change, or internal conflict" in response


def test_provider_independent_recovery_answers_constitutional_resilience_question():
    from deterministic_answer_recovery import compose_recovery

    response = compose_recovery(QUERY)
    paragraphs = [part.strip() for part in response.split("\\n\\n") if part.strip()]
    assert len(paragraphs) == 3
    for mechanism in (
        "shared rules and principles",
        "resolve disputes and review decisions",
        "legitimate dissent",
        "accountable adaptation",
        "shocks or change",
    ):
        assert mechanism in response
    assert "The question about" not in response
    assert "A useful answer should distinguish" not in response


def test_canonical_doorway_is_verified_current_page_not_superseded_slug():
    fixture = json.loads(FIXTURE.read_text(encoding="utf-8"))
    doorway = fixture["doorway"]
    assert doorway["wordpress_page_id"] == 75221
    assert doorway["status"] == "publish"
    assert doorway["url"] == DOORWAY
    assert "/institutional-cornerstones/" not in doorway["url"]


def test_final_response_quality_floor_rejects_screenshot_generic_template():
    from general_guide_composition import enforce_final_response_quality_floor

    screenshot_response = (
        "The question about constitutional reasoning contribute to institutional resilience can be approached by first identifying the main issue and the decision or understanding at stake. "
        "A useful answer should distinguish what is established from what is inferred rather than fill gaps with confidence.\n\n"
        "The next step is to examine the most relevant facts, relationships, and plausible explanations. Ask which evidence would distinguish them, whose perspective may be missing, and whether any assumption is doing more work than the facts justify.\n\n"
        "This provides a grounded starting point without pretending to know details the question has not supplied. Where the evidence is incomplete, say what can reasonably be concluded and what remains open, instead of replacing the answer with a generic refusal."
    )
    try:
        enforce_final_response_quality_floor(QUERY, {"response": screenshot_response})
    except ValueError as exc:
        assert "quality floor" in str(exc)
    else:
        raise AssertionError("Known generic investigation-template answer escaped final quality floor")


def test_final_response_quality_floor_accepts_approved_substantive_exemplar():
    from general_guide_composition import enforce_final_response_quality_floor

    fixture = json.loads(FIXTURE.read_text(encoding="utf-8"))
    candidate = {"response": fixture["response"]}
    result = enforce_final_response_quality_floor(QUERY, candidate)
    assert result["final_response_quality_floor"] == "PASS"
    for mechanism in (
        "Stability through shared expectations",
        "Conflict-resolution mechanisms",
        "Adaptability with safeguards",
        "Legitimacy and trust infrastructure",
        "Governance architecture",
    ):
        assert mechanism in result["response"]
    assert "structural scaffolding" in result["response"]


def test_final_response_quality_floor_rejects_generic_template_for_other_query_too():
    from general_guide_composition import enforce_final_response_quality_floor

    generic = (
        "The question can be approached by first identifying the main issue and decision at stake.\n\n"
        "The next step is to examine the most relevant facts, relationships, and plausible explanations.\n\n"
        "This provides a grounded starting point without pretending to know details the question has not supplied."
    )
    try:
        enforce_final_response_quality_floor("How should a team handle conflict?", {"response": generic})
    except ValueError:
        pass
    else:
        raise AssertionError("Generic process-template answer escaped final response quality floor")
