"""Behavioral regression for the registered outer recovery middleware."""
import json
import sys
import types
import unittest
from unittest.mock import patch

from starlette.requests import Request
from starlette.responses import StreamingResponse
from fastapi import FastAPI

# Import actual middleware without loading provider services. These stubs are
# temporary: restore the original process-wide module entries immediately
# after guide_runtime has captured the middleware function.
_STUBBED_MODULE_NAMES = (
    "use_core", "fsd_api", "fsd_episode_api", "safety_cross_instance",
)
_original_modules = {
    name: sys.modules.get(name) for name in _STUBBED_MODULE_NAMES
}
class StubApp:
    def middleware(self, _kind):
        return lambda fn: fn
stub_core = types.ModuleType("use_core")
stub_core.app = StubApp()
sys.modules["use_core"] = stub_core
for module_name, register_name in (
    ("fsd_api", "register_fsd_routes"),
    ("fsd_episode_api", "register_fsd_episode_routes"),
    ("safety_cross_instance", "register_safety_cross_instance_routes"),
):
    module = types.ModuleType(module_name)
    setattr(module, register_name, lambda *args, **kwargs: None)
    sys.modules[module_name] = module

try:
    import guide_runtime
finally:
    for module_name, original in _original_modules.items():
        if original is None:
            sys.modules.pop(module_name, None)
        else:
            sys.modules[module_name] = original


def make_request(path="/api/query"):
    scope = {
        "type": "http", "asgi": {"version": "3.0"},
        "http_version": "1.1", "method": "POST", "scheme": "http",
        "path": path, "raw_path": path.encode(), "query_string": b"",
        "headers": [(b"host", b"testserver")], "client": ("testclient", 1),
        "server": ("testserver", 80),
    }
    return Request(scope)


async def response_json(result):
    if hasattr(result, "body"):
        return json.loads(result.body)
    return json.loads(b"".join([chunk async for chunk in result.body_iterator]))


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
        body = await response_json(result)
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
        body = await response_json(result)
        self.assertEqual(result.status_code, 503)
        self.assertEqual(body["ok"], False)
        self.assertEqual(body["response"], "")
        # Failure envelope may be reconstructed by the shared boundary; it
        # must remain fail-closed and not claim answer recovery.

    async def test_floor_rejection_diagnostic_survives_outer_runtime(self):
        failure = {"ok": False, "query": "What does integration mean across cognitive, emotional, ethical, and spiritual dimensions?", "response": "", "message": "original failure"}
        async def call_next(_request):
            async def chunks():
                yield json.dumps(failure).encode()
            return StreamingResponse(chunks(), status_code=503)
        bounded = {
            "ok": False, "response": "", "message": "floor rejected",
            "visitor_recovery_diagnostic": {
                "status": "rejected_by_response_floor",
                "reason": "task_fit_not_demonstrated",
                "failed_checks": ["cross_dimension_relationship_explained"],
            },
        }
        with patch("gold_star_response_floor.apply_response_floor_boundary", return_value=(bounded, 503)):
            result = await guide_runtime._guide_outer_query_failure_recovery(make_request(), call_next)
        body = await response_json(result)
        self.assertEqual(result.status_code, 503)
        self.assertEqual(body["visitor_recovery_diagnostic"]["reason"], "task_fit_not_demonstrated")
        self.assertEqual(body["visitor_recovery_diagnostic"]["failed_checks"], ["cross_dimension_relationship_explained"])

    async def test_success_response_is_preserved(self):
        original = {"ok": True, "query": "normal", "response": "already good"}
        async def call_next(_request):
            async def chunks():
                yield json.dumps(original).encode()
            return StreamingResponse(chunks(), status_code=200)
        result = await guide_runtime._guide_outer_query_failure_recovery(make_request(), call_next)
        body = await response_json(result)
        self.assertEqual(body, original)
        self.assertEqual(result.status_code, 200)


if __name__ == "__main__":
    unittest.main()
