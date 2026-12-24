"""Outer main.app ASGI visitor response privacy integration test.

Synthetic inner JSON response is passed through the real outer request boundary;
no provider or retrieval calls are made.
"""
import json

from fastapi.testclient import TestClient
import main


def test_outer_asgi_json_boundary_redacts_internal_trace_fields():
    async def synthetic_inner(scope, receive, send):
        payload = {
            "ok": False,
            "query": "synthetic failure",
            "response": "Bounded synthetic recovery.",
            "error_type": "synthetic_test_failure",
            "request_correlation_id": "inner-correlation",
            "response_provenance": {"class": "synthetic_recovery"},
            "build_provenance": {"version": "fixture"},
            "_gold_star_adjudication_trace": {"candidate_ids": ["private-candidate"]},
            "_gold_star_provider_candidate_matches_payload": {"match": "internal"},
            "provider_route_trace": {"events": [{"provider": "private-route"}]},
        }
        body = json.dumps(payload).encode("utf-8")
        await send({
            "type": "http.response.start",
            "status": 200,
            "headers": [(b"content-type", b"application/json"), (b"content-length", str(len(body)).encode())],
        })
        await send({"type": "http.response.body", "body": body, "more_body": False})

    original_inner = main._use_request_boundary
    original_finalizer = main._guide_finalize_visitor_payload
    main._use_request_boundary = synthetic_inner
    # Keep the fixture focused on the outer response serialization boundary;
    # the inner Gold Star adjudication finalizer requires a request-local trace.
    main._guide_finalize_visitor_payload = lambda payload, query: payload
    try:
        client = TestClient(main.app)
        response = client.post("/api/query", json={"query": "synthetic failure"})
    finally:
        main._use_request_boundary = original_inner
        main._guide_finalize_visitor_payload = original_finalizer

    assert response.status_code == 200
    raw = response.content
    body = response.json()
    for field in (
        "_gold_star_adjudication_trace",
        "_gold_star_provider_candidate_matches_payload",
        "provider_route_trace",
    ):
        assert field.encode("utf-8") not in raw
        assert field not in body
    assert body["response"] == "Bounded synthetic recovery."
    assert body["error_type"] == "synthetic_test_failure"
    assert body["response_provenance"] == {"class": "synthetic_recovery"}
    assert body["build_provenance"] == {"version": "fixture"}
    assert len(body["request_correlation_id"]) == 32


def test_outer_asgi_sse_completion_payload_redacts_internal_trace_fields():
    async def synthetic_inner(scope, receive, send):
        payload = {
            "ok": False,
            "query": "synthetic failure",
            "response": "Bounded synthetic recovery.",
            "error_type": "synthetic_test_failure",
            "request_correlation_id": "inner-correlation",
            "response_provenance": {"class": "synthetic_recovery"},
            "build_provenance": {"version": "fixture"},
            "_gold_star_adjudication_trace": {"candidate_ids": ["private-candidate"]},
            "_gold_star_provider_candidate_matches_payload": {"match": "internal"},
            "provider_route_trace": {"events": [{"provider": "private-route"}]},
        }
        body = json.dumps(payload).encode("utf-8")
        await send({
            "type": "http.response.start",
            "status": 200,
            "headers": [(b"content-type", b"application/json"), (b"content-length", str(len(body)).encode())],
        })
        await send({"type": "http.response.body", "body": body, "more_body": False})

    original_inner = main._use_request_boundary
    original_finalizer = main._guide_finalize_visitor_payload
    main._use_request_boundary = synthetic_inner
    main._guide_finalize_visitor_payload = lambda payload, query: payload
    try:
        client = TestClient(main.app)
        response = client.post("/api/query-stream", json={"query": "synthetic failure"})
    finally:
        main._use_request_boundary = original_inner
        main._guide_finalize_visitor_payload = original_finalizer

    assert response.status_code == 200
    raw = response.content
    assert b"event: response_complete" in raw
    for field in (
        "_gold_star_adjudication_trace",
        "_gold_star_provider_candidate_matches_payload",
        "provider_route_trace",
    ):
        assert field.encode("utf-8") not in raw
    assert b"Bounded synthetic recovery." in raw
    assert b"synthetic_test_failure" in raw
    assert b"synthetic_recovery" in raw
    assert b'"version":"fixture"' in raw


def test_outer_asgi_sse_target_exception_does_not_expose_exception_detail():
    secret_detail = "private-route-trace credential=synthetic-secret"

    async def synthetic_inner(scope, receive, send):
        raise RuntimeError(secret_detail)

    original_inner = main._use_request_boundary
    original_finalizer = main._guide_finalize_visitor_payload
    main._use_request_boundary = synthetic_inner
    main._guide_finalize_visitor_payload = lambda payload, query: payload
    try:
        client = TestClient(main.app)
        response = client.post("/api/query-stream", json={"query": "synthetic exception"})
    finally:
        main._use_request_boundary = original_inner
        main._guide_finalize_visitor_payload = original_finalizer

    raw = response.content
    assert response.status_code == 200
    assert b"event: stream_failed" in raw
    assert b'"error_type":"target_application_failure"' in raw
    assert b'"state_commit":"none"' in raw
    assert secret_detail.encode("utf-8") not in raw
    assert b"synthetic-secret" not in raw


def test_outer_asgi_sse_http_error_emits_bounded_failure_event():
    async def synthetic_inner(scope, receive, send):
        payload = {
            "error_type": "synthetic_target_error",
            "_gold_star_adjudication_trace": {"secret": "private-adjudication"},
            "_gold_star_provider_candidate_matches_payload": {"secret": "private-match"},
            "provider_route_trace": {"secret": "private-route"},
        }
        body = json.dumps(payload).encode("utf-8")
        await send({
            "type": "http.response.start",
            "status": 503,
            "headers": [(b"content-type", b"application/json"), (b"content-length", str(len(body)).encode())],
        })
        await send({"type": "http.response.body", "body": body, "more_body": False})

    original_inner = main._use_request_boundary
    original_finalizer = main._guide_finalize_visitor_payload
    main._use_request_boundary = synthetic_inner
    main._guide_finalize_visitor_payload = lambda payload, query: payload
    try:
        client = TestClient(main.app)
        response = client.post("/api/query-stream", json={"query": "synthetic http error"})
    finally:
        main._use_request_boundary = original_inner
        main._guide_finalize_visitor_payload = original_finalizer

    raw = response.content
    assert response.status_code == 200
    assert b"event: stream_failed" in raw
    assert b'"status":503' in raw
    assert b'"error_type":"visitor_answer_unavailable"' in raw
    assert b'"state_commit":"none"' in raw
    for secret in (b"private-adjudication", b"private-match", b"private-route"):
        assert secret not in raw
    for field in (
        b"_gold_star_adjudication_trace",
        b"_gold_star_provider_candidate_matches_payload",
        b"provider_route_trace",
    ):
        assert field not in raw
