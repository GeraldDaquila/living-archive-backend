"""Behavioral regression for the registered outer recovery middleware."""
import json
import unittest
from unittest.mock import patch

from starlette.requests import Request
from starlette.responses import StreamingResponse

import guide_runtime


def make_request(path="/api/query"):
    scope = {
        "type": "http", "asgi": {"version": "3.0"},
        "http_version": "1.1", "method": "POST", "scheme": "http",
        "path": path, "raw_path": path.encode(), "query_string": b"",
        "headers": [(b"host", b"testserver")], "client": ("testclient", 1),
        "server": ("testserver", 80),
    }
    return Request(scope)


class OuterRuntimeQueryExceptionBehaviorTests(unittest.IsolatedAsyncioTestCase):
    async def test_streamed_failed_envelope_is_recovered_and_json_body_returned(self):
        failure = {"ok": False, "query": "How do fear, identity, belonging, and status influence judgment?", "response": ""}
        async def call_next(_request):
            async def chunks():
                yield json.dumps(failure).encode()
            return StreamingResponse(chunks(), status_code=503, headers={"x-test": "preserved"})
        bounded = {
            "ok": True, "query": failure["query"], "response": "Substantive bounded recovery.",
            "visitor_transport_recovery": {"answer_recovered": True},
        }
        with patch("gold_star_response_floor.apply_response_floor_boundary", return_value=(bounded, 200)):
            result = await guide_runtime._guide_outer_query_failure_recovery(make_request(), call_next)
        body = json.loads(b"".join([chunk async for chunk in result.body_iterator]))
        self.assertEqual(result.status_code, 200)
        self.assertEqual(body["response"], "Substantive bounded recovery.")
        self.assertEqual(result.headers.get("x-test"), "preserved")

    async def test_streamed_unknown_failure_is_rebuilt_not_emptied(self):
        failure = {"ok": False, "query": "unknown question", "response": "", "message": "original failure"}
        async def call_next(_request):
            async def chunks():
                yield json.dumps(failure).encode()
            return StreamingResponse(chunks(), status_code=503)
        bounded = {"ok": False, "response": "", "visitor_transport_recovery": {"answer_recovered": False}}
        with patch("gold_star_response_floor.apply_response_floor_boundary", return_value=(bounded, 503)):
            result = await guide_runtime._guide_outer_query_failure_recovery(make_request(), call_next)
        body = json.loads(b"".join([chunk async for chunk in result.body_iterator]))
        self.assertEqual(result.status_code, 503)
        self.assertEqual(body["message"], "original failure")

    async def test_success_response_is_preserved(self):
        original = {"ok": True, "query": "normal", "response": "already good"}
        async def call_next(_request):
            async def chunks():
                yield json.dumps(original).encode()
            return StreamingResponse(chunks(), status_code=200)
        result = await guide_runtime._guide_outer_query_failure_recovery(make_request(), call_next)
        body = json.loads(b"".join([chunk async for chunk in result.body_iterator]))
        self.assertEqual(body, original)
        self.assertEqual(result.status_code, 200)


if __name__ == "__main__":
    unittest.main()
