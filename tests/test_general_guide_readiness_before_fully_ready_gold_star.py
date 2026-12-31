import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
FIXTURE = ROOT / "tests/fixtures/general-guide-readiness-before-fully-ready-gold-star-2026-12-16.json"
REGISTRY = ROOT / "docs/qa/gold_standard_registry.json"
BENCHMARK_ID = "general-guide-readiness-before-fully-ready-gold-star-2026-12-16"


def _load(path):
    return json.loads(path.read_text(encoding="utf-8"))


def test_readiness_response_is_frozen_verbatim_and_owner_approved():
    record = _load(FIXTURE)
    assert record["benchmark_id"] == BENCHMARK_ID
    assert record["status"] == "USER_APPROVED_GOLD_STANDARD"
    assert record["user_reviewed_response"] is True
    assert record["explicit_user_elevation_approval"] is True
    assert record["quality_adjudication"]["adjudicated_by"] == "Gerald Daquila"
    assert record["quality_adjudication"]["status"] == "PASS_GOLD_STAR_QUALITY_REVIEW"
    assert hashlib.sha256(record["query"].encode()).hexdigest() == record["quality_adjudication"]["question_sha256"]
    assert hashlib.sha256(record["expected_response"].encode()).hexdigest() == record["quality_adjudication"]["response_sha256"]


def test_readiness_gold_star_has_exact_question_only_authority_and_owner_authorized_doorway():
    record = _load(FIXTURE)
    capabilities = record["gold_star_capabilities"]
    assert record["runtime_transfer"] is False
    assert capabilities["standalone_response_quality_exemplar"] is True
    assert capabilities["exact_answer_authority"] is True
    assert capabilities["exact_question_authority"] is True
    assert capabilities["exact_question_only_serving"] is True
    assert capabilities["active_quality_contributor"] is False
    assert capabilities["deterministic_fallback_eligible"] is False
    assert capabilities["doorway_authority"] is True
    assert record["doorway_authority"] is True
    assert record["numbering_status"] == "UNASSIGNED"
    assert record["expected_doorway"]["title"] == "Becoming Fully Human"
    assert record["expected_doorway"]["url"] == "https://geralddaquila.com/2026/10/05/the-architecture-of-human-development/"
    assert record["doorway_status"] == "VERIFIED_CANONICAL_DESTINATION"
    assert "owner-authorized verified doorway" in record["assertions"][-1]


def test_readiness_gold_star_matches_the_single_canonical_record():
    registry = _load(REGISTRY)
    matches = [r for r in registry["records"] if r.get("benchmark_id") == BENCHMARK_ID]
    assert len(matches) == 1
    assert matches[0] == _load(FIXTURE)


def test_readiness_answer_preserves_the_distinction_and_responsible_action_sequence():
    answer = _load(FIXTURE)["expected_response"].casefold()
    for phrase in (
        "confidence is a feeling, not a reliable test of competence",
        "discomfort that accompanies growth",
        "legitimate authority and consent",
        "serious gaps in safety, essential competence, or irreversible consequences",
        "the smallest responsible step",
        "remain accountable",
    ):
        assert phrase in answer


def test_readiness_gold_star_resolves_exact_only_from_authoritative_registry():
    from general_guide_gold_standards import resolve_exact_gold_standard

    question = "How can a person act wisely before they feel fully ready?"
    standard = resolve_exact_gold_standard(question)
    record = _load(FIXTURE)
    assert standard is not None
    assert standard["benchmark_id"] == BENCHMARK_ID
    assert standard["expected_response"] == record["expected_response"]
    assert standard["gold_star_capabilities"]["exact_question_only_serving"] is True
    assert resolve_exact_gold_standard("How can someone act wisely before feeling ready?") is None
