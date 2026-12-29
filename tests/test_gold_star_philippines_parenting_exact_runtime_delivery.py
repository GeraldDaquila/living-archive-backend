import json
from pathlib import Path

from general_guide_gold_standards import resolve_exact_gold_standard
from gold_star_exact_answer_delivery import enforce_exact_gold_star_delivery
from gold_star_lessons import active_quality_contribution, deterministic_fallback_contribution


FIXTURE_PATH = Path(
    "tests/fixtures/general-guide-philippines-parenting-risk-hope-family-choice-gold-star-2026-12-08.json"
)


def test_approved_philippines_parenting_gold_star_is_runtime_exact_authority():
    fixture = json.loads(FIXTURE_PATH.read_text(encoding="utf-8"))
    record = resolve_exact_gold_standard(fixture["query"])

    assert record is not None
    assert record["benchmark_id"] == fixture["benchmark_id"]
    assert record["expected_response"] == fixture["expected_response"]
    assert record["gold_star_capabilities"]["exact_answer_authority"] is True
    assert record["gold_star_capabilities"]["exact_question_only_serving"] is True
    assert record["gold_star_capabilities"]["active_quality_contributor"] is False
    assert record["gold_star_capabilities"]["deterministic_fallback_eligible"] is False
    # The canonical registry and approved fixture both retain the 2026-12-09
    # owner-approved replacement doorway; stale prior UI metadata is not authority.
    assert record["expected_doorway"] == fixture["expected_doorway"]
    assert record["doorway_status"] == "USER_APPROVED_GOLD_STANDARD"



def test_live_acceptance_fixture_query_resolves_to_same_immutable_gold_star():
    fixture = json.loads(FIXTURE_PATH.read_text(encoding="utf-8"))
    # The live smoke script sends PHILIPPINES_FIXTURE["query"] first. Guard
    # that exact fixture string, not a similar paraphrase, against fallthrough.
    live_acceptance_query = fixture["query"]
    canonical = resolve_exact_gold_standard(fixture["query"])
    live = resolve_exact_gold_standard(live_acceptance_query)

    assert canonical is not None
    assert live is not None
    assert live["benchmark_id"] == canonical["benchmark_id"]
    assert live["expected_response"] == fixture["expected_response"]
    assert live["gold_star_capabilities"]["exact_question_only_serving"] is True


def test_registered_no_article_paraphrase_resolves_to_same_immutable_gold_star():
    fixture = json.loads(FIXTURE_PATH.read_text(encoding="utf-8"))
    live_acceptance_query = (
        "Why would anyone choose to raise children in Philippines when there are "
        "many societal problems (poverty, low-trust, high-power distance), as well "
        "as natural disasters (typhoons, earthquakes, volcanic eruptions)?"
    )
    canonical = resolve_exact_gold_standard(fixture["query"])
    alias = resolve_exact_gold_standard(live_acceptance_query)

    assert canonical is not None
    assert alias is not None
    assert alias["benchmark_id"] == canonical["benchmark_id"]
    assert alias["expected_response"] == fixture["expected_response"]
    assert alias["gold_star_capabilities"]["exact_question_only_serving"] is True

def test_exact_gold_star_terminal_delivery_overwrites_generic_composition_verbatim():
    fixture = json.loads(FIXTURE_PATH.read_text(encoding="utf-8"))
    record = resolve_exact_gold_standard(fixture["query"])
    assert record is not None

    # Simulate the failure shown in the visitor UI: a schema-valid but
    # materially weaker provider/composer answer and an unapproved doorway.
    payload = {
        "ok": True,
        "response": (
            "People choose to raise children in the Philippines despite poverty "
            "because family ties are strong and communities are resilient."
        ),
        "recommendation": {
            "title": fixture["observed_doorway_title"],
            "url": "https://example.invalid/unapproved",
        },
    }
    result = enforce_exact_gold_star_delivery(payload, record)
    assert result["response"] == fixture["expected_response"]
    assert result["response"] != payload["response"]
    assert result["recommendation"] == fixture["expected_doorway"]
    assert result["doorway_decision"] == "selected"
    assert result["doorway_selection_source"] == "canonical_gold_star_registry"


def test_standalone_exemplar_never_enters_cross_question_learning_or_fallback():
    fixture = json.loads(FIXTURE_PATH.read_text(encoding="utf-8"))
    other_question = (
        "How do families weigh parenting hopes against social and environmental risk?"
    )
    contribution = active_quality_contribution(other_question)
    assert contribution is None or contribution["benchmark_id"] != fixture["benchmark_id"]
    assert deterministic_fallback_contribution(other_question) is None


def test_canonical_gold_star_alias_survives_duplicate_legacy_registry_record():
    from general_guide_gold_standards import load_approved_standards

    fixture = json.loads(FIXTURE_PATH.read_text(encoding="utf-8"))
    live_smoke_alias = (
        "Why would anyone choose to raise children in Philippines when there are "
        "many societal problems (poverty, low-trust, high-power distance), as well "
        "as natural disasters (typhoons, earthquakes, volcanic eruptions)?"
    )
    unregistered_paraphrase = (
        "Why would anyone choose to raise children in the Philippines when there "
        "are many societal problems (poverty, low-trust, high-power distance), as "
        "well as natural disasters (typhoons, earthquakes, volcanic eruptions)?"
    )
    standards = load_approved_standards()
    fixture_record = next(
        record for record in standards.values()
        if record.get("query") == fixture["query"]
    )

    # Only the no-article wording is explicitly approved as an exact alias.
    # The superficially similar "anyone ... in the Philippines" wording remains
    # an unregistered paraphrase and must not inherit the frozen answer.
    assert live_smoke_alias in fixture_record["exact_query_aliases"]
    resolved = resolve_exact_gold_standard(live_smoke_alias)
    assert resolved is not None
    assert resolved["benchmark_id"] == fixture["benchmark_id"]
    assert resolved["expected_response"] == fixture["expected_response"]
    assert resolved["gold_star_capabilities"]["exact_answer_authority"] is True
    assert unregistered_paraphrase not in fixture_record["exact_query_aliases"]
    assert resolve_exact_gold_standard(unregistered_paraphrase) is None
