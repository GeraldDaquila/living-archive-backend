from gold_star_exact_answer_delivery import enforce_exact_gold_star_delivery


def test_exact_gold_star_replaces_generic_doorway_with_relevant_archive_path():
    payload = {
        "response": "Canonical frozen answer",
        "recommendation": {"title": "Unrelated ARC II card", "url": "/arc-ii"},
        "canonical_doorway": {"title": "Unrelated ARC II card", "url": "/arc-ii"},
        "doorway_title": "Unrelated ARC II card",
        "doorway_url": "/arc-ii",
        "doorway_rationale": "Generic continuation",
    }
    standard = {
        "expected_response": "Canonical frozen answer",
        "expected_doorway": {
            "title": "ARC XII — Complexity & Systems Thinking",
            "url": "https://geralddaquila.com/arc-xii-complexity-systems-thinking/",
            "rationale": "Explore partial visibility, hidden interactions, and system awareness.",
        },
        "doorway_status": "RELEVANT_DOORWAY_APPROVED",
    }

    result = enforce_exact_gold_star_delivery(payload, standard)

    assert result["response"] == "Canonical frozen answer"
    assert result["recommendation"]["title"] == "ARC XII — Complexity & Systems Thinking"
    assert result["recommendation"]["url"] == standard["expected_doorway"]["url"]
    assert result["canonical_doorway"] == result["recommendation"]
    assert result["doorway_decision"] == "selected"
    assert result["doorway_selection_status"] == "exact_gold_star_relevant_doorway_approved"
    assert payload["recommendation"]["title"] == "Unrelated ARC II card"


def test_exact_gold_star_without_doorway_keeps_explicit_omission():
    payload = {
        "response": "Canonical frozen answer",
        "recommendation": {"title": "generic"},
        "doorway": {"title": "stale"},
        "authoritative_doorway": {"title": "stale"},
    }
    standard = {"expected_doorway": None, "doorway_status": "INTENTIONALLY_NONE_APPROVED"}
    result = enforce_exact_gold_star_delivery(payload, standard)
    assert result["response"] == "Canonical frozen answer"
    for field in ("recommendation", "doorway", "authoritative_doorway"):
        assert field not in result
    assert result["doorway_decision"] == "INTENTIONALLY_NONE_APPROVED"


def test_unreviewed_doorway_record_does_not_override_payload():
    payload = {"response": "answer", "recommendation": {"title": "existing"}}
    standard = {"expected_doorway": None, "doorway_status": "NOT_EVALUATED"}
    assert enforce_exact_gold_star_delivery(payload, standard) == payload


def test_observed_unverified_doorway_is_suppressed_at_exact_delivery():
    payload = {
        "response": "Frozen canonical answer",
        "recommendation": {"title": "Observed link", "url": "https://example.invalid/"},
        "canonical_doorway": {"title": "Observed link", "url": "https://example.invalid/"},
        "doorway_title": "Observed link",
        "doorway_url": "https://example.invalid/",
        "continue_exploring": {"title": "Observed link"},
        "doorway": {"title": "Observed link"},
        "authoritative_doorway": {"title": "Observed link"},
    }
    standard = {
        "expected_response": "Frozen canonical answer",
        "expected_doorway": None,
        "doorway_status": "OBSERVED_UNVERIFIED_NOT_APPROVED",
    }
    result = enforce_exact_gold_star_delivery(payload, standard)
    assert result["response"] == "Frozen canonical answer"
    for field in (
        "recommendation", "canonical_doorway", "doorway_url",
        "continue_exploring", "doorway", "authoritative_doorway",
    ):
        assert field not in result
    assert result["doorway_selection_status"] == "exact_gold_star_unverified_doorway_suppressed"


def test_owner_authorized_readiness_gold_star_restores_verified_original_doorway_without_mutating_answer():
    import hashlib
    import json
    from pathlib import Path

    registry_path = Path(__file__).resolve().parents[1] / "docs/qa/gold_standard_registry.json"
    registry = json.loads(registry_path.read_text(encoding="utf-8"))
    standard = next(
        record for record in registry["records"]
        if record["query"] == "How can a person act wisely before they feel fully ready?"
    )
    expected_digest = "74e14b1ad9a20ec69695c359247db7720b61383f1c264e2faccf23e100e4427e"
    assert hashlib.sha256(standard["expected_response"].encode("utf-8")).hexdigest() == expected_digest
    assert standard["status"] == "USER_APPROVED_GOLD_STANDARD"
    assert standard["assistant_assessment_out_of_10"] == 8.8
    assert standard["rating"] is None
    assert standard["numbering_status"] == "UNASSIGNED"
    assert standard["expected_doorway"] == {
        "title": "Becoming Fully Human",
        "url": "https://geralddaquila.com/2026/10/05/the-architecture-of-human-development/",
        "rationale": "Continue into the Living Archive's cornerstone exploration of human development as an integrated process of maturity, capability, and responsible stewardship.",
    }
    assert standard["doorway_status"] == "VERIFIED_CANONICAL_DESTINATION"
    assert standard["doorway_authority"] is True
    assert standard["doorway_recovery"]["status"] == "OWNER_AUTHORIZED_METADATA_RECOVERY"

    delivered = enforce_exact_gold_star_delivery(
        {"response": "not canonical", "recommendation": {"title": "generic"}},
        standard,
    )
    assert delivered["response"] == standard["expected_response"]
    assert delivered["recommendation"]["title"] == "Becoming Fully Human"
    assert delivered["recommendation"]["url"] == standard["expected_doorway"]["url"]
    assert delivered["recommendation"]["rationale"] == standard["expected_doorway"]["rationale"]
    assert delivered["canonical_doorway"] == delivered["recommendation"]
    assert delivered["continue_exploring"] == delivered["recommendation"]
    assert delivered["continuation_resource"] == delivered["recommendation"]
    assert delivered["follow_up_resource"] == delivered["recommendation"]
    assert delivered["doorway"] == delivered["recommendation"]
    assert delivered["authoritative_doorway"] == delivered["recommendation"]
    for alias in (
        "recommendation", "canonical_doorway", "continue_exploring",
        "continuation_resource", "follow_up_resource", "doorway",
        "authoritative_doorway",
    ):
        assert delivered[alias]["rationale"] == standard["expected_doorway"]["rationale"]
    assert delivered["doorway_title"] == "Becoming Fully Human"
    assert delivered["doorway_url"] == standard["expected_doorway"]["url"]
    assert delivered["doorway_decision"] == "selected"
    assert delivered["doorway_selection_source"] == "canonical_gold_star_registry"


def test_exact_gold_star_fast_path_serializes_complete_runtime_identity(monkeypatch):
    import asyncio
    import json
    import main
    import guide_doorway_registry

    monkeypatch.setattr(
        guide_doorway_registry,
        "apply_registered_query_doorway",
        lambda payload, query: payload,
    )
    monkeypatch.setattr(main, "_gold_star_attach_route_context", lambda payload, query, route: payload)
    monkeypatch.setattr(main, "_sanitize_visitor_trace_payload", lambda payload: payload)
    monkeypatch.setattr(main, "RUNTIME_SOURCE_SHA256", "runtime-manifest-sha")
    monkeypatch.setattr(main, "DEPLOYMENT_FINGERPRINT", "USE-v489.315-source-derived")
    monkeypatch.setattr(main.use_core, "RUNTIME_BOOT_ID", "boot-instance-123")
    monkeypatch.setenv("RENDER_GIT_COMMIT", "commit-123")

    token = main._gold_star_ledger.begin_request_context("a" * 32)
    sent = []

    async def send(message):
        sent.append(message)

    try:
        asyncio.run(
            main._use_send_exact_gold_star_json(
                send,
                {
                    "ok": True,
                    "version": "v489.315",
                    "query": "What is a leverage point?",
                    "intent": "TOPICAL_INQUIRY",
                    "response": "Canonical frozen answer",
                },
                {
                    "expected_response": "Canonical frozen answer",
                    "expected_doorway": None,
                    "doorway_status": "INTENTIONALLY_NONE_APPROVED",
                },
            )
        )
    finally:
        main._gold_star_ledger.end_request_context(token)

    body = next(item["body"] for item in sent if item["type"] == "http.response.body")
    payload = json.loads(body)
    assert payload["response"] == "Canonical frozen answer"
    assert payload["fingerprint"] == "USE-v489.315-source-derived"
    assert payload["source_sha256"] == "runtime-manifest-sha"
    assert payload["boot_id"] == "boot-instance-123"
    assert payload["deployment_commit_sha"] == "commit-123"
    assert payload["request_id"] == "a" * 32


def test_integration_audit_exposes_the_same_runtime_identity(monkeypatch):
    import main

    monkeypatch.setattr(main, "RUNTIME_SOURCE_SHA256", "runtime-manifest-sha")
    monkeypatch.setattr(main, "DEPLOYMENT_FINGERPRINT", "USE-v489.315-source-derived")
    monkeypatch.setattr(main.use_core, "RUNTIME_BOOT_ID", "boot-instance-123")
    monkeypatch.setenv("RENDER_GIT_COMMIT", "commit-123")

    audit = main.ecosystem_integration_audit()

    assert audit["source_sha256"] == "runtime-manifest-sha"
    assert audit["fingerprint"] == "USE-v489.315-source-derived"
    assert audit["boot_id"] == "boot-instance-123"
    assert audit["deployment_commit_sha"] == "commit-123"
