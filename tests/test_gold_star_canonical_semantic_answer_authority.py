import pytest

from gold_star_canonical_semantic_answer_authority import (
    resolve_canonical_gold_star_answer,
)


@pytest.fixture(autouse=True)
def _canonical_fixture_records_are_authorized(monkeypatch):
    import gold_star_quality_admission as admission
    monkeypatch.setattr(admission, "_canonical_quality_blocks", lambda _benchmark_id, _canonical_records_by_id=None: False)


def _record(benchmark_id="approved-1", query="How does stewardship support systems?", answer="Frozen canonical answer"):
    return {
        "benchmark_id": benchmark_id,
        "query": query,
        "expected_response": answer,
        "status": "USER_APPROVED_GOLD_STANDARD",
        "gold_star_capabilities": {"exact_answer_authority": True},
    }


def test_semantic_equivalent_delivers_same_frozen_answer_verbatim(monkeypatch):
    record = _record()
    standards = {record["query"]: record}
    monkeypatch.setattr(
        "general_guide_gold_standards.resolve_exact_gold_standard",
        lambda _q: None,
    )
    result = resolve_canonical_gold_star_answer(
        "How can stewardship help a complex system?",
        standards,
        semantic_ranker=lambda _q, records: {records[0]["benchmark_id"]: 0.93},
    )
    assert result["canonical_response"] == "Frozen canonical answer"
    assert result["match_type"] == "semantic"
    assert result["verbatim_required"] is True


def test_ambiguous_similarity_abstains_to_normal_answer_path(monkeypatch):
    record = _record()
    standards = {record["query"]: record}
    monkeypatch.setattr(
        "general_guide_gold_standards.resolve_exact_gold_standard",
        lambda _q: None,
    )
    result = resolve_canonical_gold_star_answer(
        "A related but different question",
        standards,
        semantic_ranker=lambda _q, records: {records[0]["benchmark_id"]: 0.84},
    )
    assert result is None


def test_close_competing_matches_abstain(monkeypatch):
    one = _record("one", "Question one", "Answer one")
    two = _record("two", "Question two", "Answer two")
    monkeypatch.setattr(
        "general_guide_gold_standards.resolve_exact_gold_standard",
        lambda _q: None,
    )
    result = resolve_canonical_gold_star_answer(
        "Unclear thematic question",
        {"one": one, "two": two},
        semantic_ranker=lambda _q, records: {"one": 0.92, "two": 0.89},
    )
    assert result is None


def test_unapproved_or_non_authoritative_record_never_serves(monkeypatch):
    record = _record()
    record["gold_star_capabilities"]["exact_answer_authority"] = False
    monkeypatch.setattr(
        "general_guide_gold_standards.resolve_exact_gold_standard",
        lambda _q: None,
    )
    result = resolve_canonical_gold_star_answer(
        "Strong paraphrase",
        {"record": record},
        semantic_ranker=lambda _q, records: {"approved-1": 0.99},
    )
    assert result is None


def test_ranker_failure_abstains_safely(monkeypatch):
    record = _record()
    monkeypatch.setattr(
        "general_guide_gold_standards.resolve_exact_gold_standard",
        lambda _q: None,
    )
    def broken_ranker(_q, _records):
        raise RuntimeError("index unavailable")
    assert resolve_canonical_gold_star_answer(
        "Possible paraphrase", {"record": record}, semantic_ranker=broken_ranker
    ) is None


def test_exact_approved_answer_precedes_semantic_ranker(monkeypatch):
    record = _record()
    monkeypatch.setattr(
        "general_guide_gold_standards.resolve_exact_gold_standard",
        lambda _q: record,
    )
    def should_not_run(_q, _records):
        raise AssertionError("exact match should resolve before semantic ranking")
    result = resolve_canonical_gold_star_answer(
        record["query"], {record["query"]: record}, semantic_ranker=should_not_run
    )
    assert result["canonical_response"] == record["expected_response"]
    assert result["match_type"] == "exact"


def test_registered_philippines_parenting_aliases_resolve_but_unregistered_paraphrase_does_not():
    from general_guide_gold_standards import resolve_exact_gold_standard

    canonical = resolve_exact_gold_standard(
        "Why would someone choose to raise children in the Philippines when there are many societal problems (poverty, low-trust, high-power distance), as well as natural disasters (typhoons, earthquakes, volcanic eruptions)?"
    )
    registered_alias = resolve_exact_gold_standard(
        "Why would anyone choose to raise children in the Philippines when there are many societal problems (poverty, low-trust, high-power distance), as well as natural disasters (typhoons, earthquakes, volcanic eruptions)?"
    )
    unregistered_paraphrase = resolve_exact_gold_standard(
        "Why would anyone decide to raise a family in the Philippines despite its societal problems and natural-disaster risks?"
    )
    assert canonical is not None
    assert canonical["gold_star_capabilities"]["exact_question_only_serving"] is True
    assert registered_alias is not None
    assert registered_alias["benchmark_id"] == canonical["benchmark_id"]
    assert registered_alias["expected_response"] == canonical["expected_response"]
    assert unregistered_paraphrase is None


def test_exact_query_only_record_is_excluded_from_semantic_candidate_pool(monkeypatch):
    record = _record()
    record["gold_star_capabilities"]["exact_question_only_serving"] = True
    monkeypatch.setattr(
        "general_guide_gold_standards.resolve_exact_gold_standard",
        lambda _q: None,
    )
    seen = []

    def ranker(_q, records):
        seen.extend(records)
        return {record["benchmark_id"]: 0.99}

    result = resolve_canonical_gold_star_answer(
        "A highly similar but non-identical question",
        {record["query"]: record},
        semantic_ranker=ranker,
    )
    assert result is None
    assert seen == []


def test_exact_query_only_record_still_resolves_exactly(monkeypatch):
    record = _record()
    record["gold_star_capabilities"]["exact_question_only_serving"] = True
    monkeypatch.setattr(
        "general_guide_gold_standards.resolve_exact_gold_standard",
        lambda question: record if question == record["query"] else None,
    )

    def should_not_run(_q, _records):
        raise AssertionError("exact-only record must not reach semantic ranking")

    result = resolve_canonical_gold_star_answer(
        record["query"],
        {record["query"]: record},
        semantic_ranker=should_not_run,
    )
    assert result is not None
    assert result["canonical_response"] == record["expected_response"]
    assert result["match_type"] == "exact"
