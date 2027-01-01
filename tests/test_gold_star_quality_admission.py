from gold_star_quality_admission import gold_star_quality_admitted, gold_star_runtime_admitted, DIMENSIONS, CANONICAL_REGISTRY_PATH

def passed():
    return {"status":"PASS_GOLD_STAR_QUALITY_REVIEW","rubric_version":"GOLD_STAR_ADAPTIVE_INTELLIGENCE_STANDARD_V2","reviewed_by":"independent_quality_review","reviewed_at":"2026-12-09","criterion_level_rationale":"Independent criterion-level review confirms question fit, epistemic integrity, resolution, and adaptive integrity across all dimensions.","dimension_scores":{d:4.5 for d in DIMENSIONS}}

def test_revoked_or_pending_quality_fails_closed_even_with_owner_approval():
    for status in ("QUALITY_REVOKED_PENDING_REBUILD","FAIL_GOLD_STAR_QUALITY_REVIEW","QUALITY_REVIEW_PENDING","NEEDS_REBUILD","NOT_ADMITTED"):
        assert not gold_star_quality_admitted({"status":status,"explicit_user_elevation_approval":True})

def test_failed_or_malformed_adjudication_blocks_approved_record():
    for q in ({"status":"FAIL_GOLD_STAR_QUALITY_REVIEW"},{"status":"PASS_GOLD_STAR_QUALITY_REVIEW","rubric_version":"wrong"},"malformed"):
        assert not gold_star_quality_admitted({"status":"USER_APPROVED_GOLD_STANDARD","quality_adjudication":q})

def test_complete_quality_pass_admits_quality_only_not_runtime_authority():
    record={"status":"USER_APPROVED_GOLD_STANDARD","quality_adjudication":passed()}
    assert gold_star_quality_admitted(record)
    assert record.get("gold_star_capabilities") is None

def test_legacy_approved_without_v2_review_remains_compatible():
    legacy = {"status":"USER_APPROVED_GOLD_STANDARD"}
    assert gold_star_quality_admitted(legacy)
    # The V3 artifact-bound two-stage packet is not retroactively required
    # for legacy records that predate the V3 elevation protocol.
    assert gold_star_runtime_admitted(legacy)
    assert not gold_star_quality_admitted({"status":"CANDIDATE_PENDING_USER_REVIEW"})

def test_low_or_missing_dimension_fails_closed():
    q=passed(); q["dimension_scores"]["discernment_and_epistemic_integrity"]=3.0
    assert not gold_star_quality_admitted({"status":"USER_APPROVED_GOLD_STANDARD","quality_adjudication":q})


def test_canonical_revocation_blocks_stale_approved_legacy_projection(tmp_path, monkeypatch):
    import json
    import gold_star_quality_admission as admission
    benchmark_id = "general-guide-discernment-under-overload-2026-12-08"
    canonical = {"records": [{
        "benchmark_id": benchmark_id,
        "status": "QUALITY_REVOKED_PENDING_REBUILD",
        "gold_star_capabilities": {
            "exact_answer_authority": False,
            "active_quality_contributor": False,
            "deterministic_fallback_eligible": False,
            "runtime_transfer": False,
        },
    }]}
    ledger = tmp_path / "canonical.json"
    ledger.write_text(json.dumps(canonical), encoding="utf-8")
    monkeypatch.setattr(admission, "CANONICAL_REGISTRY_PATH", ledger)
    stale_legacy_copy = {
        "benchmark_id": benchmark_id,
        "status": "USER_APPROVED_GOLD_STANDARD",
        "runtime_transfer": True,
        "gold_star_capabilities": {
            "exact_answer_authority": True,
            "active_quality_contributor": True,
            "deterministic_fallback_eligible": True,
        },
    }
    assert not admission.gold_star_quality_admitted(stale_legacy_copy)


def test_missing_or_malformed_canonical_ledger_fails_closed_for_known_id(tmp_path, monkeypatch):
    import gold_star_quality_admission as admission
    ledger = tmp_path / "missing.json"
    monkeypatch.setattr(admission, "CANONICAL_REGISTRY_PATH", ledger)
    assert not admission.gold_star_quality_admitted({
        "benchmark_id": "some-known-benchmark",
        "status": "USER_APPROVED_GOLD_STANDARD",
    })

def passed_v3(question="reviewed question", answer="reviewed answer"):
    import hashlib
    scores = {d: 4.6 for d in DIMENSIONS}
    for d in ("question_fit_and_competence", "discernment_and_epistemic_integrity", "resolution_and_practical_utility"):
        scores[d] = 4.7
    rationales = {d: ("Specific review of this answer's " + d + " shows question-grounded quality and a clear reason for the score.") for d in DIMENSIONS}
    return {
        "status": "PASS_GOLD_STAR_QUALITY_REVIEW",
        "rubric_version": "GOLD_STAR_QUALITY_ADMISSION_RUBRIC_V3",
        "adjudicated_by": "Gerald Daquila",
        "adjudicated_at": "2026-12-16",
        "criterion_level_rationale": "The answer states a clear thesis, develops a distinct mechanism, resolves the actual inquiry, identifies limitations, and exceeds generic treatment through grounded synthesis.",
        "dimension_scores": scores,
        "dimension_rationales": rationales,
        "response_sha256": hashlib.sha256(answer.encode("utf-8")).hexdigest(),
        "question_sha256": hashlib.sha256(question.encode("utf-8")).hexdigest(),
        "evidence_basis": "Claims are grounded in reviewed source material; interpretive claims are marked and bounded.",
        "question_fit_summary": "The answer directly addresses the visitor's stated intent and delivers the requested explanatory resolution."
    }


def _write_valid_stage2_packet(packet_dir, benchmark_id, query):
    import json
    sha = "a" * 40
    evidence_ref = "owner-retest://fixture/stage1"
    packet = {
        "protocol_version": "1.0", "change_id": benchmark_id,
        "stage1_change_approval": {"decision":"APPROVE_CHANGE","owner":"Gerald Daquila",
            "timestamp":"2026-12-16T02:29:15Z","approved_artifact_sha":sha},
        "bake": {"application_sha":sha,"build_id":"build-fixture","environment":"production-primary",
            "visitor_query":query,"visitor_route":"POST /api/query","evidence_ref":evidence_ref,
            "registry_source_sha":"b"*40,"projection_sha":"c"*40},
        "stage2_outcome_acceptance": {"decision":"ELEVATE_TO_GOLD_STAR","owner":"Gerald Daquila",
            "timestamp":"2026-12-16T10:52:56+08:00","accepted_application_sha":sha,
            "accepted_build_id":"build-fixture","accepted_evidence_ref":evidence_ref,
            "accepted_environment":"production-primary","accepted_visitor_query":query,
            "accepted_visitor_route":"POST /api/query","accepted_registry_source_sha":"b"*40,
            "accepted_projection_sha":"c"*40,"outcome_notes":"Owner explicitly approved after live retest."},
    }
    (packet_dir / f"{benchmark_id}.json").write_text(json.dumps(packet), encoding="utf-8")


def test_complete_v3_pass_requires_user_elevation_and_rubric_evidence(tmp_path, monkeypatch):
    import json
    import gold_star_quality_admission as admission
    benchmark_id = "complete-v3-pass-canonical-identity"
    query = "Reviewed readiness question"
    answer = "Reviewed readiness answer"
    adjudication = passed_v3(query, answer)
    approval = {"explicit_user_elevation_approval": True,
                "elevation_approval_evidence": "Explicit user elevation recorded after answer review."}
    canonical = {"records": [{"benchmark_id": benchmark_id, "query": query, "expected_response": answer,
        "status": "USER_APPROVED_GOLD_STANDARD", **approval,
        "quality_adjudication": adjudication}]}
    ledger = tmp_path / "canonical.json"
    ledger.write_text(json.dumps(canonical), encoding="utf-8")
    packets = tmp_path / "owner_approval_packets"; packets.mkdir()
    _write_valid_stage2_packet(packets, benchmark_id, query)
    monkeypatch.setattr(admission, "CANONICAL_REGISTRY_PATH", ledger)
    monkeypatch.setattr(admission, "OWNER_APPROVAL_PACKET_DIR", packets)
    record = {"benchmark_id": benchmark_id, "query": query, "expected_response": answer,
              "status":"USER_APPROVED_GOLD_STANDARD", **approval, "quality_adjudication": adjudication}
    assert gold_star_quality_admitted(record)
    assert not record.get("runtime_transfer", False)
    assert not (record.get("gold_star_capabilities") or {}).get("exact_answer_authority", False)

def test_v3_rejects_low_critical_dimension_and_mean():
    record = {"status":"USER_APPROVED_GOLD_STANDARD","explicit_user_elevation_approval":True,
              "elevation_approval_evidence":"Explicit approval.","quality_adjudication":passed_v3()}
    record["quality_adjudication"]["dimension_scores"]["discernment_and_epistemic_integrity"] = 4.49
    assert not gold_star_quality_admitted(record)
    record["quality_adjudication"] = passed_v3()
    record["quality_adjudication"]["dimension_scores"]["prose"] = 3.99
    assert not gold_star_quality_admitted(record)
    record["quality_adjudication"] = passed_v3()
    record["quality_adjudication"]["dimension_scores"] = {d:4.5 for d in DIMENSIONS}
    assert not gold_star_quality_admitted(record)  # mean below 4.6

def test_v3_rejects_missing_hash_rationale_evidence_or_user_approval():
    record = {"status":"USER_APPROVED_GOLD_STANDARD","explicit_user_elevation_approval":True,
              "elevation_approval_evidence":"Explicit approval.","quality_adjudication":passed_v3()}
    for field in ("response_sha256","question_sha256","evidence_basis","question_fit_summary","dimension_rationales"):
        broken = {"status":"USER_APPROVED_GOLD_STANDARD","explicit_user_elevation_approval":True,
                  "elevation_approval_evidence":"Explicit approval.","quality_adjudication":passed_v3()}
        broken["quality_adjudication"][field] = "" if field != "dimension_rationales" else {}
        assert not gold_star_quality_admitted(broken)
    record["explicit_user_elevation_approval"] = False
    assert not gold_star_quality_admitted(record)

def test_v3_rejects_nan_infinite_and_out_of_range_scores():
    for value in (float("nan"), float("inf"), 5.1, -0.1):
        record = {"status":"USER_APPROVED_GOLD_STANDARD","explicit_user_elevation_approval":True,
                  "elevation_approval_evidence":"Explicit approval.","quality_adjudication":passed_v3()}
        record["quality_adjudication"]["dimension_scores"]["prose"] = value
        assert not gold_star_quality_admitted(record)


def test_quality_admission_is_independent_of_runtime_capability_flags(tmp_path, monkeypatch):
    import json
    import gold_star_quality_admission as admission
    benchmark_id = "quality-only-no-runtime-authority"
    query = "Quality-only reviewed question"
    answer = "Quality-only reviewed answer"
    adjudication = passed_v3(query, answer)
    canonical = {"records": [{"benchmark_id": benchmark_id, "query": query, "expected_response": answer, "status": "USER_APPROVED_GOLD_STANDARD",
        "explicit_user_elevation_approval": True,
        "elevation_approval_evidence": "Canonical user approval recorded separately.",
        "quality_adjudication": adjudication, "gold_star_capabilities": {
            "exact_answer_authority": False, "active_quality_contributor": False,
            "deterministic_fallback_eligible": False, "runtime_transfer": False}}]}
    ledger = tmp_path / "canonical.json"
    ledger.write_text(json.dumps(canonical), encoding="utf-8")
    packets = tmp_path / "owner_approval_packets"; packets.mkdir()
    _write_valid_stage2_packet(packets, benchmark_id, query)
    monkeypatch.setattr(admission, "CANONICAL_REGISTRY_PATH", ledger)
    monkeypatch.setattr(admission, "OWNER_APPROVAL_PACKET_DIR", packets)
    record = {"benchmark_id": benchmark_id, "query": query, "expected_response": answer, "status": "USER_APPROVED_GOLD_STANDARD",
        "explicit_user_elevation_approval": True,
        "elevation_approval_evidence": "Approval recorded separately.",
        "quality_adjudication": adjudication, "gold_star_capabilities": {
            "exact_answer_authority": False, "active_quality_contributor": False,
            "deterministic_fallback_eligible": False, "runtime_transfer": False}}
    assert admission.gold_star_quality_admitted(record)
    assert not any(record["gold_star_capabilities"].values())


def test_owner_adjudicated_at_rejects_impossible_calendar_date():
    record = {"status": "USER_APPROVED_GOLD_STANDARD",
        "explicit_user_elevation_approval": True,
        "elevation_approval_evidence": "Approval recorded separately.",
        "quality_adjudication": passed_v3()}
    record["quality_adjudication"]["adjudicated_at"] = "2026-99-99"
    assert not gold_star_quality_admitted(record)


def test_orphan_benchmark_id_fails_closed_even_for_legacy_approved_record(tmp_path, monkeypatch):
    import json
    import gold_star_quality_admission as admission
    ledger = tmp_path / "canonical.json"
    ledger.write_text(json.dumps({"records": []}), encoding="utf-8")
    monkeypatch.setattr(admission, "CANONICAL_REGISTRY_PATH", ledger)
    orphan = {
        "benchmark_id": "not-in-canonical-registry",
        "status": "USER_APPROVED_GOLD_STANDARD",
    }
    assert not admission.gold_star_quality_admitted(orphan)


def test_duplicate_canonical_benchmark_id_fails_closed(tmp_path, monkeypatch):
    import json
    import gold_star_quality_admission as admission
    benchmark_id = "duplicated-authority"
    ledger = tmp_path / "canonical.json"
    ledger.write_text(json.dumps({"records": [
        {"benchmark_id": benchmark_id, "status": "USER_APPROVED_GOLD_STANDARD"},
        {"benchmark_id": benchmark_id, "status": "USER_APPROVED_GOLD_STANDARD"},
    ]}), encoding="utf-8")
    monkeypatch.setattr(admission, "CANONICAL_REGISTRY_PATH", ledger)
    assert not admission.gold_star_quality_admitted({
        "benchmark_id": benchmark_id, "status": "USER_APPROVED_GOLD_STANDARD"
    })


def test_v3_consumer_rejects_adjudication_drift_from_canonical_record(tmp_path, monkeypatch):
    import json
    import gold_star_quality_admission as admission
    benchmark_id = "canonical-v3-parity"
    canonical_adjudication = passed_v3()
    ledger = tmp_path / "canonical.json"
    ledger.write_text(json.dumps({"records": [{
        "benchmark_id": benchmark_id,
        "status": "USER_APPROVED_GOLD_STANDARD",
        "explicit_user_elevation_approval": True,
        "elevation_approval_evidence": "Canonical approval evidence is independently recorded.",
        "quality_adjudication": canonical_adjudication,
    }]}), encoding="utf-8")
    monkeypatch.setattr(admission, "CANONICAL_REGISTRY_PATH", ledger)
    incoming_adjudication = json.loads(json.dumps(canonical_adjudication))
    incoming_adjudication["dimension_scores"]["prose"] = 4.0
    record = {
        "benchmark_id": benchmark_id,
        "status": "USER_APPROVED_GOLD_STANDARD",
        "explicit_user_elevation_approval": True,
        "elevation_approval_evidence": "Approval recorded separately.",
        "quality_adjudication": incoming_adjudication,
    }
    assert not admission.gold_star_quality_admitted(record)


def test_v3_rejects_missing_canonical_benchmark_identity():
    record = {
        "status": "USER_APPROVED_GOLD_STANDARD",
        "explicit_user_elevation_approval": True,
        "elevation_approval_evidence": "Approval recorded separately.",
        "quality_adjudication": passed_v3(),
    }
    assert not gold_star_quality_admitted(record)


def test_v3_uses_owner_final_adjudication_not_independent_reviewer(tmp_path, monkeypatch):
    import json
    import gold_star_quality_admission as admission
    benchmark_id = "owner-final-adjudication"
    query = "Owner final reviewed question"
    answer = "Owner final reviewed answer"
    adjudication = passed_v3(query, answer)
    approval = {
        "explicit_user_elevation_approval": True,
        "elevation_approval_evidence": "Gerald explicitly instructed Gold Star elevation.",
    }
    ledger = tmp_path / "canonical.json"
    ledger.write_text(json.dumps({"records": [{
        "benchmark_id": benchmark_id, "query": query, "expected_response": answer,
        "status": "USER_APPROVED_GOLD_STANDARD",
        **approval,
        "quality_adjudication": adjudication,
    }]}), encoding="utf-8")
    packets = tmp_path / "owner_approval_packets"; packets.mkdir()
    _write_valid_stage2_packet(packets, benchmark_id, query)
    monkeypatch.setattr(admission, "CANONICAL_REGISTRY_PATH", ledger)
    monkeypatch.setattr(admission, "OWNER_APPROVAL_PACKET_DIR", packets)
    record = {
        "benchmark_id": benchmark_id, "query": query, "expected_response": answer,
        "status": "USER_APPROVED_GOLD_STANDARD",
        **approval,
        "quality_adjudication": adjudication,
    }
    assert gold_star_quality_admitted(record)
    rejected = json.loads(json.dumps(record))
    rejected["quality_adjudication"]["adjudicated_by"] = "independent_quality_review"
    assert not gold_star_quality_admitted(rejected)


def test_v3_rejects_missing_or_invalid_owner_adjudication_date():
    record = {
        "status": "USER_APPROVED_GOLD_STANDARD",
        "explicit_user_elevation_approval": True,
        "elevation_approval_evidence": "Gerald explicitly instructed Gold Star elevation.",
        "quality_adjudication": passed_v3(),
    }
    record["quality_adjudication"]["adjudicated_at"] = "2026-99-99"
    assert not gold_star_quality_admitted(record)


def test_quality_admission_reads_authoritative_canonical_ledger_not_secondary_inventory():
    from pathlib import Path
    assert Path(CANONICAL_REGISTRY_PATH).name == "gold_standard_registry.json"


def test_v3_runtime_requires_valid_stage2_packet_bound_to_exact_frozen_response(tmp_path, monkeypatch):
    import hashlib
    import json
    import gold_star_quality_admission as admission

    benchmark_id = "runtime-stage2-packet-bound"
    query = "How can a person act wisely before they feel fully ready?"
    answer = "A person should assess preparation, limits, proportionate action, and accountability."
    adjudication = passed_v3()
    adjudication["question_sha256"] = hashlib.sha256(query.encode("utf-8")).hexdigest()
    adjudication["response_sha256"] = hashlib.sha256(answer.encode("utf-8")).hexdigest()
    application_sha = "a" * 40
    registry = {"records": [{
        "benchmark_id": benchmark_id,
        "query": query,
        "expected_response": answer,
        "status": "USER_APPROVED_GOLD_STANDARD",
        "explicit_user_elevation_approval": True,
        "elevation_approval_evidence": "Gerald explicitly directed Gold Star elevation after owner retest.",
        "quality_adjudication": adjudication,
    }]}
    ledger = tmp_path / "gold_standard_registry.json"
    ledger.write_text(json.dumps(registry), encoding="utf-8")
    packets = tmp_path / "owner_approval_packets"
    packets.mkdir()
    monkeypatch.setattr(admission, "CANONICAL_REGISTRY_PATH", ledger)
    monkeypatch.setattr(admission, "OWNER_APPROVAL_PACKET_DIR", packets)
    record = registry["records"][0]

    assert admission.gold_star_quality_admitted(record)
    assert not admission.gold_star_runtime_admitted(record)

    evidence_ref = "owner-retest://stage1/screenshot-verified"
    packet = {
        "protocol_version": "1.0",
        "change_id": benchmark_id,
        "stage1_change_approval": {
            "decision": "APPROVE_CHANGE",
            "owner": "Gerald Daquila",
            "timestamp": "2026-12-16T02:29:15Z",
            "approved_artifact_sha": application_sha,
        },
        "bake": {
            "application_sha": application_sha,
            "build_id": "production-build-1",
            "environment": "production-primary",
            "visitor_query": query,
            "visitor_route": "POST /api/query",
            "evidence_ref": evidence_ref,
            "registry_source_sha": "b" * 40,
            "projection_sha": "c" * 40,
        },
        "stage2_outcome_acceptance": {
            "decision": "ELEVATE_TO_GOLD_STAR",
            "owner": "Gerald Daquila",
            "timestamp": "2026-12-16T10:52:56+08:00",
            "accepted_application_sha": application_sha,
            "accepted_build_id": "production-build-1",
            "accepted_evidence_ref": evidence_ref,
            "accepted_environment": "production-primary",
            "accepted_visitor_query": query,
            "accepted_visitor_route": "POST /api/query",
            "accepted_registry_source_sha": "b" * 40,
            "accepted_projection_sha": "c" * 40,
            "outcome_notes": "Owner explicitly reviewed the Stage 1 visitor result and directed elevation.",
        },
    }
    (packets / f"{benchmark_id}.json").write_text(json.dumps(packet), encoding="utf-8")
    assert admission.gold_star_quality_admitted(record)
    assert admission.gold_star_runtime_admitted(record)


def test_v3_runtime_rejects_packet_for_different_question_or_unapproved_stage2(tmp_path, monkeypatch):
    import hashlib
    import json
    import gold_star_quality_admission as admission

    benchmark_id = "runtime-stage2-mismatch"
    query = "Exact reviewed question"
    answer = "Exact reviewed answer"
    adjudication = passed_v3()
    adjudication["question_sha256"] = hashlib.sha256(query.encode("utf-8")).hexdigest()
    adjudication["response_sha256"] = hashlib.sha256(answer.encode("utf-8")).hexdigest()
    sha = "d" * 40
    evidence_ref = "owner-retest://evidence/2"
    packet = {
        "protocol_version": "1.0", "change_id": benchmark_id,
        "stage1_change_approval": {"decision":"APPROVE_CHANGE","owner":"Gerald Daquila",
            "timestamp":"2026-12-16T02:29:15Z","approved_artifact_sha":sha},
        "bake": {"application_sha":sha,"build_id":"build-2","environment":"production-primary",
            "visitor_query":"Different question","visitor_route":"POST /api/query",
            "evidence_ref":evidence_ref,"registry_source_sha":"e"*40,"projection_sha":"f"*40},
        "stage2_outcome_acceptance": {"decision":"HOLD","owner":"Gerald Daquila",
            "timestamp":"2026-12-16T10:52:56+08:00","accepted_application_sha":sha,
            "accepted_build_id":"build-2","accepted_evidence_ref":evidence_ref,
            "accepted_environment":"production-primary","accepted_visitor_query":"Different question",
            "accepted_visitor_route":"POST /api/query","accepted_registry_source_sha":"e"*40,
            "accepted_projection_sha":"f"*40,"outcome_notes":"Not approved."},
    }
    packets = tmp_path / "owner_approval_packets"
    packets.mkdir()
    (packets / f"{benchmark_id}.json").write_text(json.dumps(packet), encoding="utf-8")
    ledger = tmp_path / "gold_standard_registry.json"
    record = {"benchmark_id":benchmark_id,"query":query,"expected_response":answer,
        "status":"USER_APPROVED_GOLD_STANDARD","explicit_user_elevation_approval":True,
        "elevation_approval_evidence":"An unstructured claim cannot replace the Stage 2 packet.",
        "quality_adjudication":adjudication}
    ledger.write_text(json.dumps({"records":[record]}), encoding="utf-8")
    monkeypatch.setattr(admission,"CANONICAL_REGISTRY_PATH",ledger)
    monkeypatch.setattr(admission,"OWNER_APPROVAL_PACKET_DIR",packets)
    assert admission.gold_star_quality_admitted(record)
    assert not admission.gold_star_runtime_admitted(record)



def test_canonical_snapshot_admission_does_not_read_registry_again(monkeypatch):
    import gold_star_quality_admission as admission

    class ForbiddenRead:
        def read_text(self, **_kwargs):
            raise AssertionError("snapshot-backed admission must not reread the registry")

    monkeypatch.setattr(admission, "CANONICAL_REGISTRY_PATH", ForbiddenRead())
    benchmark_id = "snapshot-approved"
    snapshot = {
        benchmark_id: [{
            "benchmark_id": benchmark_id,
            "status": "USER_APPROVED_GOLD_STANDARD",
        }]
    }
    assert admission.gold_star_quality_admitted({
        "benchmark_id": benchmark_id,
        "status": "USER_APPROVED_GOLD_STANDARD",
    }, snapshot)


def test_canonical_snapshot_duplicate_ids_fail_closed():
    import gold_star_quality_admission as admission

    benchmark_id = "duplicate-snapshot-id"
    snapshot = {
        benchmark_id: [
            {"benchmark_id": benchmark_id, "status": "USER_APPROVED_GOLD_STANDARD"},
            {"benchmark_id": benchmark_id, "status": "USER_APPROVED_GOLD_STANDARD"},
        ]
    }
    assert not admission.gold_star_quality_admitted({
        "benchmark_id": benchmark_id,
        "status": "USER_APPROVED_GOLD_STANDARD",
    }, snapshot)


def test_approved_standards_reuses_single_canonical_registry_read(monkeypatch):
    import json
    import general_guide_gold_standards as standards_module

    class CountingRegistry:
        def __init__(self):
            self.read_count = 0

        def read_text(self, encoding):
            assert encoding == "utf-8"
            self.read_count += 1
            return json.dumps({"records": [], "exact_query_release_candidates": []})

    registry = CountingRegistry()
    monkeypatch.setattr(standards_module, "_REGISTRY_PATH", registry)
    monkeypatch.setattr(standards_module, "_CANONICAL_GOLD_STAR_REGISTRY_PATH", registry)

    loaded = standards_module.load_approved_standards()

    assert loaded == {}
    assert registry.read_count == 1
    assert loaded.canonical_records_by_id == {}
