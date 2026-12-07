import hashlib, json, re
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
REGISTRY=ROOT/"docs/qa/gold_standard_registry.json"
FIXTURE=ROOT/"tests/fixtures/general-guide-map-framework-witness-essay-practical-guide-gold-star-2026-12-02.json"

def test_exact_response_is_frozen_in_registry():
    f=json.loads(FIXTURE.read_text()); r=json.loads(REGISTRY.read_text())
    rows=[x for x in r["records"] if x["benchmark_id"]==f["benchmark_id"]]
    assert len(rows)==1 and rows[0]==f
    assert f["status"]=="USER_APPROVED_GOLD_STANDARD" and f["user_reviewed_response"] and f["explicit_user_elevation_approval"]
    for phrase in ("A map is","A framework is","A witness","An essay is","A practical guide is"): assert phrase in f["expected_response"]

def test_screenshot_provenance_does_not_authorize_doorway():
    f=json.loads(FIXTURE.read_text()); p=f["provenance"]
    assert p["screenshot_sha256"]=="0c8df07721f5ea1b24317981f8a4fd6d2ec3b9b3e830215729011f47598bb8c3"
    assert p["live_render_verification"]["visitor_question"]==f["query"]
    assert p["live_render_verification"]["doorway_title"]=="Simulation-Based Leadership: Why Real Capability Only Shows Under Constraint"
    assert p["live_render_verification"]["doorway_url"]==""
    assert f["expected_doorway"] is None and f["doorway_status"]=="OBSERVED_UNVERIFIED_NOT_APPROVED"

def test_standalone_boundary_and_question_family_identity():
    f=json.loads(FIXTURE.read_text()); c=f["gold_star_capabilities"]
    assert f["runtime_transfer"] is False and c["standalone_response_quality_exemplar"] is True
    assert c["exact_answer_authority"] is False and c["active_quality_contributor"] is False and c["deterministic_fallback_eligible"] is False
    assert f["numbering_status"]=="UNASSIGNED" and "gold_star_number" not in f
    n=re.sub(r"\s+"," ",f["query"]).strip().casefold(); n=re.sub(r"[?.!]+$","",n).strip()
    assert f["question_family_review"]["family_id"]=="qf-"+hashlib.sha256(n.encode()).hexdigest()[:16]

def test_canonical_inventory_reconciles():
    r=json.loads(REGISTRY.read_text()); a=r["audit"]; approved=[x for x in r["records"] if x.get("status")=="USER_APPROVED_GOLD_STANDARD"]
    assert a==r["integrity_audit"]
    assert a["registry_record_count"]==len(r["records"])
    assert a["approved_gold_star_count"]==len(approved)
    assert a["active_quality_contributor_count"]==sum(x.get("runtime_transfer") is True for x in approved)
    quality=[x for x in approved if x.get("gold_star_capabilities",{}).get("generation_class")=="user_approved_response_quality_exemplar"]
    standalone=[x for x in approved if x.get("gold_star_capabilities",{}).get("standalone_response_quality_exemplar") is True]
    assert a["approved_response_quality_exemplar_count"]==len(quality)
    assert a["standalone_response_quality_exemplar_count"]==len(standalone)
    assert a["unassigned_approved_gold_star_count"]==sum(1 for x in approved if x.get("numbering_status")=="UNASSIGNED")

