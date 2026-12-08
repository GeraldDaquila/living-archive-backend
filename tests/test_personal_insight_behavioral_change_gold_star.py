import json
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
REG=ROOT/"docs/qa/gold_star_registry.json"
FIX=ROOT/"tests/fixtures/general-guide-personal-insight-behavioral-change-gold-star-2026-12-08.json"
ID="general-guide-personal-insight-behavioral-change-2026-12-08"
def test_exact_answer_fixture_parity_and_explicit_approval():
 r=json.loads(REG.read_text()); f=json.loads(FIX.read_text()); x=next(z for z in r["records"] if z["benchmark_id"]==ID)
 assert x["query"]==f["question"] and x["expected_response"]==f["response"]
 assert x["status"]=="USER_APPROVED_GOLD_STANDARD" and x["explicit_user_elevation_approval"] is True

def test_standalone_authority_boundary():
 r=json.loads(REG.read_text()); x=next(z for z in r["records"] if z["benchmark_id"]==ID); c=x["gold_star_capabilities"]
 assert x["runtime_transfer"] is False and c["exact_answer_authority"] is False and c["active_quality_contributor"] is False and c["deterministic_fallback_eligible"] is False
 assert x["numbering_status"]=="UNASSIGNED"
 assert x["question_family_review"]["family_id"]=="qf-0e3cd3082dcd47de"

def test_five_mechanisms_and_behavioral_change_synthesis():
 f=json.loads(FIX.read_text()); a=f["response"]
 for q in ("Understanding–behavior gap","Deeply embedded assumptions","Self-referential loops","Ego and identity protection","Scarcity of experiential evidence","insight is necessary but not sufficient"):
  assert q in a
