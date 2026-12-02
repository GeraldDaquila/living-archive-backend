"""Regression coverage for benchmark reporting under uneven domain sample sizes."""
import asyncio, json
from pathlib import Path
import benchmark_reporting_contract as contract
from gold_star_route_capabilities import route_capability
import main
QUESTION = "How should USE report a 95% benchmark success rate when some domains have very few test questions and others have extensive coverage?"

def test_question_and_paraphrases_are_recognized():
    assert contract.is_benchmark_domain_sample_reporting_question(QUESTION)
    assert contract.is_benchmark_domain_sample_reporting_question("How should we present benchmark accuracy when some subject areas have only a few test items?")
    assert contract.is_benchmark_domain_sample_reporting_question("What does a 95 percent pass rate mean across unevenly sampled evaluation domains?")

def test_adjacent_questions_are_not_captured():
    negatives=("How do I design a benchmark for a new model?","What is a confidence interval?","How many Gold Stars are approved?","Where can I find resources about life choices?","What is the benchmark result?")
    assert all(not contract.is_benchmark_domain_sample_reporting_question(q) for q in negatives)

def test_response_distinguishes_aggregates_and_uncertainty():
    answer=contract.benchmark_domain_sample_reporting_response()
    assert contract.has_benchmark_domain_sample_reporting_response(answer)
    assert "total successful questions divided by total questions tested" in answer
    assert "arithmetic mean of the domain success rates" in answer
    assert "not a pooled question-level success rate" in answer
    assert "not as a pass or a failure" in answer
    assert "they do not repair biased or unrepresentative test questions" in answer
    assert "confidence interval for the overall micro-average" in answer
    assert "cluster-aware bootstrap" in answer

def test_basic_inquiry_routes_before_retrieval_and_provider(monkeypatch):
    def forbidden(*args,**kwargs): raise AssertionError("Must not invoke retrieval or provider.")
    monkeypatch.setattr(main.use_core,"fetch_canonical_context",forbidden)
    monkeypatch.setattr(main,"route_with_model_bank",forbidden)
    payload=main._basic_inquiry_response(QUESTION)
    assert contract.has_benchmark_domain_sample_reporting_response(payload["response"])
    assert payload["processing"]=="benchmark_domain_sample_reporting_deterministic"
    assert payload["route_source"]=="benchmark_domain_sample_reporting_early_boundary"
    assert payload["response_provenance"]["llm_invoked"] is False
    assert payload["recommendation"] is None and payload["canonical_doorway"] is None
    assert payload["doorway_decision"]=="omit"

def test_terminal_policy_repairs_answer_and_clears_stale_recommendations():
    stale={"response":"A 95% result is good.","recommendation":{"title":"Living Life Sans Regrets","url":"https://example.invalid/"},"canonical_doorway":{"title":"Living Life Sans Regrets"},"doorway":{"title":"Living Life Sans Regrets"},"continue_exploring":{"title":"Living Life Sans Regrets"},"related_resource":{"title":"Living Life Sans Regrets"},"doorway_title":"Living Life Sans Regrets","doorway_url":"https://example.invalid/"}
    result=main._guide_enforce_terminal_doorway_policy(stale,QUESTION)
    assert contract.has_benchmark_domain_sample_reporting_response(result["response"])
    for key in ("recommendation","recommendations","canonical_doorway","authoritative_doorway","canonical_recommendation","archive_doorway","recommended_resource","recommended_resources","doorway","continue_exploring","related_resource"):
        assert result[key] is None
    assert result["doorway_title"]==result["doorway_url"]==""
    assert result["doorway_decision"]=="omit"
    assert result["doorway_selection_status"]=="AUTHORIZED_OMISSION"
    assert result["navigation_suppressed_by_task_contract"] is True

async def _post_outer_boundary(query):
    body=json.dumps({"query":query,"history":[]}).encode(); sent=[]; consumed=False
    async def receive():
        nonlocal consumed
        if not consumed:
            consumed=True
            return {"type":"http.request","body":body,"more_body":False}
        return {"type":"http.disconnect"}
    async def send(message): sent.append(message)
    scope={"type":"http","asgi":{"version":"3.0","spec_version":"2.3"},"http_version":"1.1","method":"POST","scheme":"https","path":"/api/query","raw_path":b"/api/query","query_string":b"","root_path":"","headers":[(b"content-type",b"application/json")],"client":("127.0.0.1",43123),"server":("testserver",443)}
    await main._guide_outer_visitor_response_boundary(scope,receive,send)
    start=next(m for m in sent if m["type"]=="http.response.start")
    raw=b"".join(m.get("body",b"") for m in sent if m["type"]=="http.response.body")
    return start["status"],json.loads(raw.decode())

def test_exact_question_passes_outer_asgi_boundary_in_deterministic_only_mode(monkeypatch):
    def forbidden(*args,**kwargs): raise AssertionError("Must not invoke retrieval or provider.")
    monkeypatch.setenv("USE_REASONING_PROVIDER_MODE","deterministic_only")
    monkeypatch.setattr(main.use_core,"fetch_canonical_context",forbidden)
    monkeypatch.setattr(main,"route_with_model_bank",forbidden)
    status,payload=asyncio.run(_post_outer_boundary(QUESTION))
    assert status==200 and payload["ok"] is True
    assert contract.has_benchmark_domain_sample_reporting_response(payload["response"])
    assert payload["route_source"]=="benchmark_domain_sample_reporting_early_boundary"
    assert payload["response_provenance"]["llm_invoked"] is False
    assert payload.get("recommendation") is None and payload.get("canonical_doorway") is None
    assert payload.get("doorway_decision")=="omit"

def test_route_capability_is_registered_with_bounded_evidence_scope():
    capability = route_capability("benchmark_domain_sample_reporting_early_boundary")
    assert capability["declaration_status"] == "declared"
    assert capability["route_class"] == "answer_first_deterministic_method"
    assert "benchmark_domain_sample_reporting" in capability["supported_task_families"]
    assert "claim_of_unmeasured_domain_reliability" in capability["unsupported_task_families"]
    assert capability["semantic_competence_certified"] is False

def test_original_screenshot_is_preserved_as_immutable_nearmiss():
    fixture_path = Path(__file__).parent / "fixtures" / "general-guide-benchmark-domain-sample-reporting-nearmiss-2026-12-02.json"
    fixture = json.loads(fixture_path.read_text(encoding="utf-8"))
    assert fixture["status"] == "IMMUTABLE_NEAR_MISS"
    assert fixture["screenshot_sha256"] == "40aaadccacc2f6d19025d8104ab4359696f5e254434da57e591c28065a0a4c9c"
    assert "weighted or median rate" in fixture["response"]
    assert fixture["doorway"]["panel_heading"] == "CONTINUE EXPLORING"
    assert fixture["doorway"]["title"] == "Living Life Sans Regrets: A Multidisciplinary Guide for New Graduates"
    assert fixture["doorway"]["url"] is None
    assert fixture["preservation_note"].startswith("Preserve the observed answer")
