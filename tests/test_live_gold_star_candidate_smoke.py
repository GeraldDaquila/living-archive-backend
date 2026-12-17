"""Tests for candidate-scoped Gold Star live acceptance selection and boundaries."""
import importlib.util
import subprocess
import sys
from pathlib import Path

MODULE = Path(__file__).parents[1] / "scripts" / "live_gold_star_candidate_smoke.py"
spec = importlib.util.spec_from_file_location("candidate_smoke", MODULE)
smoke = importlib.util.module_from_spec(spec)
spec.loader.exec_module(smoke)


def record(benchmark_id, status, **extra):
    return {"benchmark_id": benchmark_id, "status": status, **extra}


def registry(records=(), stage1=()):
    return {"records": list(records), "exact_query_release_candidates": list(stage1)}


def test_selects_only_newly_approved_gold_star_records():
    base = registry(records=[record("old", smoke.APPROVED)])
    current = registry(records=[
        record("old", smoke.APPROVED),
        record("new", smoke.APPROVED),
        record("pending", "PENDING_GOLD_STAR_QUALITY_REVIEW"),
    ])
    assert smoke.candidates_for_push(base, current) == ["new"]


def test_selects_new_stage1_retest_authorization():
    base = registry(stage1=[record("existing", smoke.STAGE1)])
    current = registry(stage1=[
        record("existing", smoke.STAGE1),
        record("new-stage1", smoke.STAGE1),
        record("not-ready", "PENDING"),
    ])
    assert smoke.candidates_for_push(base, current) == ["existing", "new-stage1"]


def test_does_not_reselect_existing_approved_records():
    current = registry(records=[record("already-approved", smoke.APPROVED)])
    assert smoke.candidates_for_push(current, current) == []


def test_candidate_lookup_rejects_nonapproved_gold_star():
    current = registry(records=[record("pending", "PENDING_GOLD_STAR_QUALITY_REVIEW")])
    try:
        smoke.candidate_for(current, "pending")
    except ValueError as exc:
        assert "status must be" in str(exc)
    else:
        raise AssertionError("pending candidate must not pass live acceptance selection")


def test_candidate_lookup_rejects_duplicate_ids_across_registry_collections():
    current = registry(
        records=[record("duplicate", smoke.APPROVED)],
        stage1=[record("duplicate", smoke.STAGE1)],
    )
    try:
        smoke.candidate_for(current, "duplicate")
    except ValueError as exc:
        assert "duplicate candidate" in str(exc)
    else:
        raise AssertionError("duplicate candidate identity must fail closed")


def test_non_runtime_gold_star_remains_a_valid_but_non_live_candidate():
    current = registry(records=[record(
        "standalone",
        smoke.APPROVED,
        query="A question",
        expected_response="A frozen response",
        gold_star_capabilities={"exact_answer_authority": False},
    )])
    kind, candidate = smoke.candidate_for(current, "standalone")
    assert kind == "gold_star"
    assert candidate["gold_star_capabilities"]["exact_answer_authority"] is False


def test_stage1_doorway_contract_requires_canonical_final_boundary():
    expected = {"title": "Canonical Doorway", "url": "https://example.org/canonical"}
    payload = {
        "recommendation": expected,
        "doorway_title": expected["title"],
        "doorway_url": expected["url"],
        "canonical_doorway": expected,
        "authoritative_doorway": expected,
        "doorway": expected,
        "continue_exploring": expected,
        "continuation_resource": expected,
        "follow_up_resource": expected,
        "doorway_decision": "selected",
        "doorway_selection_source": "canonical_query_doorway_registry",
        "route_source": "guide_final_visitor_boundary",
    }
    assert smoke.validate_stage1_doorway("primary", payload, expected) is None


def test_stage1_doorway_contract_rejects_noncanonical_alias():
    expected = {"title": "Canonical Doorway", "url": "https://example.org/canonical"}
    payload = {
        "recommendation": expected,
        "doorway_title": expected["title"],
        "doorway_url": expected["url"],
        "canonical_doorway": expected,
        "authoritative_doorway": expected,
        "doorway_decision": "selected",
        "doorway_selection_source": "canonical_query_doorway_registry",
        "recommended_resources": [{"title": "Unexpected"}],
        "route_source": "guide_final_visitor_boundary",
    }
    try:
        smoke.validate_stage1_doorway("primary", payload, expected)
    except AssertionError as exc:
        assert "doorway/final-boundary mismatch" in str(exc)
    else:
        raise AssertionError("noncanonical doorway alias must fail closed")


def test_deterministic_answer_mismatch_fails_without_retry(monkeypatch):
    calls = []
    def request(*args, **kwargs):
        calls.append((args, kwargs))
        return 200, {"ok": True, "response": "wrong response"}
    monkeypatch.setattr(smoke, "_json_request", request)
    monkeypatch.setattr(smoke.time, "sleep", lambda *_: None)
    try:
        smoke.post_exact_query("primary", "https://example.org", "question", "expected")
    except AssertionError as exc:
        assert "candidate answer mismatch" in str(exc)
    else:
        raise AssertionError("deterministic response mismatch must fail")
    assert len(calls) == 1


def test_transient_transport_failure_gets_only_one_bounded_retry(monkeypatch):
    import urllib.error

    calls = []
    def request(*args, **kwargs):
        calls.append((args, kwargs))
        if len(calls) == 1:
            raise urllib.error.URLError("temporary connection failure")
        return 200, {"ok": True, "response": "expected"}
    monkeypatch.setattr(smoke, "_json_request", request)
    monkeypatch.setattr(smoke.time, "sleep", lambda *_: None)
    result = smoke.post_exact_query("primary", "https://example.org", "question", "expected")
    assert result["response"] == "expected"
    assert len(calls) == 2


def test_stage1_live_candidate_requires_exact_question_only_and_limited_authority(monkeypatch):
    current = registry(stage1=[record(
        "stage1",
        smoke.STAGE1,
        query="Question",
        expected_response="Answer",
        gold_star_capabilities={
            "exact_answer_authority": True,
            "exact_question_only_serving": True,
            "active_quality_contributor": False,
            "deterministic_fallback_eligible": False,
            "doorway_authority": False,
        },
    )])
    monkeypatch.setattr(smoke, "wait_for_deployment", lambda *_: {})
    monkeypatch.setattr(smoke, "post_exact_query", lambda *_: {"response": "Answer", "route_source": "guide_final_visitor_boundary"})
    assert smoke.validate_candidate("stage1", current, "a" * 40) == "pass"


def test_stage1_live_candidate_rejects_authority_expansion_before_network():
    current = registry(stage1=[record(
        "stage1",
        smoke.STAGE1,
        query="Question",
        expected_response="Answer",
        gold_star_capabilities={
            "exact_answer_authority": True,
            "exact_question_only_serving": True,
            "active_quality_contributor": True,
            "deterministic_fallback_eligible": False,
            "doorway_authority": False,
        },
    )])
    try:
        smoke.validate_candidate("stage1", current, "a" * 40)
    except ValueError as exc:
        assert "authority boundary" in str(exc)
    else:
        raise AssertionError("Stage 1 candidate must not gain broader Gold Star authority")


def test_unapproved_doorway_is_rejected_for_exact_answer_candidate():
    try:
        smoke.validate_no_doorway(
            "primary",
            {"doorway_title": "Unapproved", "doorway_url": "https://example.org"},
            "candidate",
        )
    except AssertionError as exc:
        assert "unapproved doorway" in str(exc)
    else:
        raise AssertionError("candidate without doorway authority must not expose a doorway")


def test_no_doorway_candidate_accepts_empty_doorway_fields():
    assert smoke.validate_no_doorway(
        "primary",
        {
            "doorway_title": "", "doorway_url": None, "recommendation": None,
            "continue_exploring": None, "continuation_resource": None,
            "follow_up_resource": None, "doorway": None,
        },
        "candidate",
    ) is None

def test_no_doorway_candidate_rejects_every_canonical_exact_gold_star_alias():
    for field in ("continue_exploring", "continuation_resource", "follow_up_resource", "doorway"):
        try:
            smoke.validate_no_doorway("primary", {field: {"title": "Unauthorized"}}, "candidate")
        except AssertionError as exc:
            assert "unapproved doorway" in str(exc)
        else:
            raise AssertionError(f"no-doorway Gold Star must reject alias {field}")


def test_approved_gold_star_doorway_uses_gold_star_final_boundary_route():
    expected = {
        "title": "Approved",
        "url": "https://example.org/approved",
        "rationale": "An approved continuation.",
    }
    payload = {
        "recommendation": expected,
        "doorway_title": expected["title"],
        "doorway_url": expected["url"],
        "canonical_doorway": expected,
        "authoritative_doorway": expected,
        "doorway_decision": "selected",
        "doorway_selection_source": "canonical_gold_star_registry",
        "continue_exploring": expected,
        "continuation_resource": expected,
        "follow_up_resource": expected,
        "doorway": expected,
        "route_source": "guide_final_visitor_boundary",
    }
    assert smoke.validate_stage1_doorway(
        "primary", payload, expected, "guide_final_visitor_boundary",
        expected_source="canonical_gold_star_registry",
    ) is None

    incomplete = dict(payload)
    incomplete.pop("continue_exploring")
    try:
        smoke.validate_stage1_doorway(
            "primary", incomplete, expected, "guide_final_visitor_boundary",
            expected_source="canonical_gold_star_registry",
        )
    except AssertionError as exc:
        assert "alias_mismatches" in str(exc)
    else:
        raise AssertionError("exact Gold Star delivery must expose every canonical visitor alias")

    missing_rationale = dict(payload)
    missing_rationale["recommendation"] = {"title": expected["title"], "url": expected["url"]}
    try:
        smoke.validate_stage1_doorway(
            "primary", missing_rationale, expected, "guide_final_visitor_boundary",
            expected_source="canonical_gold_star_registry",
        )
    except AssertionError as exc:
        assert "doorway/final-boundary mismatch" in str(exc)
    else:
        raise AssertionError("visitor card must carry the approved rationale inside recommendation")


def test_exact_gold_star_uses_separate_query_doorway_without_expanding_gold_star_authority(monkeypatch):
    query = "What does it mean to become more capable of responsibility?"
    doorway = smoke.QUERY_DOORWAYS[query.casefold()]
    candidate = record(
        "responsibility-capacity",
        smoke.APPROVED,
        query=query,
        expected_response="Frozen exact answer.",
        expected_doorway=None,
        gold_star_capabilities={
            "exact_answer_authority": True,
            "exact_question_only_serving": True,
            "doorway_authority": False,
            "active_quality_contributor": False,
            "deterministic_fallback_eligible": False,
        },
    )
    current = registry(records=[candidate])
    card = {
        "title": doorway["title"],
        "url": doorway["url"],
        "rationale": doorway["rationale"],
    }
    payload = {
        "ok": True,
        "response": "Frozen exact answer.",
        "route_source": "guide_final_visitor_boundary",
        "recommendation": card,
        "canonical_doorway": card,
        "authoritative_doorway": card,
        "doorway": card,
        "continue_exploring": card,
        "continuation_resource": card,
        "follow_up_resource": card,
        "doorway_title": card["title"],
        "doorway_url": card["url"],
        "doorway_decision": "selected",
        "doorway_selection_source": "canonical_query_doorway_registry",
    }
    monkeypatch.setattr(smoke, "wait_for_deployment", lambda *_: {})
    monkeypatch.setattr(smoke, "post_exact_query", lambda *_: payload)
    assert smoke.validate_candidate("responsibility-capacity", current, "a" * 40) == "pass"
    # The destination belongs to the exact-query doorway registry, not to the
    # Gold Star record's own doorway-authority capability.
    assert candidate["gold_star_capabilities"]["doorway_authority"] is False
    assert candidate["expected_doorway"] is None


def test_query_registered_doorway_requires_every_browser_continuation_alias():
    expected = smoke.QUERY_DOORWAYS["what does it mean to become more capable of responsibility?"]
    card = {"title": expected["title"], "url": expected["url"], "rationale": expected["rationale"]}
    payload = {
        "recommendation": card,
        "canonical_doorway": card,
        "authoritative_doorway": card,
        "doorway_title": card["title"],
        "doorway_url": card["url"],
        "doorway_decision": "selected",
        "doorway_selection_source": "canonical_query_doorway_registry",
        "route_source": "guide_final_visitor_boundary",
    }
    try:
        smoke.validate_stage1_doorway("primary", payload, expected)
    except AssertionError as exc:
        assert "alias_mismatches" in str(exc)
    else:
        raise AssertionError("query-registered doorway must expose every browser continuation alias")



def test_live_acceptance_cli_resolves_backend_modules_outside_repo_working_directory(tmp_path):
    """The production workflow invokes this file by path from the repository root."""
    completed = subprocess.run(
        [sys.executable, str(MODULE), "--help"],
        cwd=tmp_path,
        text=True,
        capture_output=True,
        timeout=15,
        check=False,
    )
    assert completed.returncode == 0, completed.stderr
    assert "--candidate-id" in completed.stdout
