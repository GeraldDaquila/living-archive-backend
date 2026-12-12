import unittest
from unittest.mock import Mock
from urllib.parse import parse_qs, urlparse

from render_account_inventory_audit import EXPECTED, WORKSPACE_ID, audit, fetch_services


class Response:
    def __init__(self, payload):
        import json
        self.body = json.dumps(payload).encode("utf-8")

    def __enter__(self):
        return self

    def __exit__(self, *args):
        return False

    def read(self):
        return self.body


class RenderAccountInventoryAuditTests(unittest.TestCase):
    def services(self, overrides=None, extra=None, missing=None):
        overrides = overrides or {}
        missing = set(missing or [])
        values = []
        for i, (name, status) in enumerate(EXPECTED.items()):
            if name in missing:
                continue
            values.append({"service": {"id": f"srv-{i}", "ownerId": WORKSPACE_ID,
                                      "name": name, "suspended": overrides.get(name, status)}})
        values.extend(extra or [])
        return values

    def test_expected_inventory_and_states_pass(self):
        self.assertEqual(audit(self.services()), [])

    def test_unapproved_living_archive_runtime_fails(self):
        failures = audit(self.services(extra=[{"service": {"id": "srv-extra", "ownerId": WORKSPACE_ID,
            "name": "living-archive-new-preview", "suspended": "not_suspended"}}]))
        self.assertTrue(any("Unapproved" in failure for failure in failures))

    def test_candidate_resumed_fails(self):
        failures = audit(self.services(overrides={"living-archive-pr2814-quality-floor-candidate": "not_suspended"}))
        self.assertTrue(any("pr2814" in failure and "expected suspended" in failure for failure in failures))

    def test_primary_suspended_fails(self):
        failures = audit(self.services(overrides={"living-archive-backend": "suspended"}))
        self.assertTrue(any("living-archive-backend" in failure and "expected suspended" in failure for failure in failures))

    def test_missing_expected_service_fails(self):
        failures = audit(self.services(missing=["living-archive-backend"]))
        self.assertTrue(any("missing" in failure for failure in failures))

    def test_unrelated_service_in_workspace_ignored(self):
        values = self.services(extra=[{"service": {"id": "srv-other", "ownerId": WORKSPACE_ID,
            "name": "mini-use-payhip", "suspended": "not_suspended"}}])
        self.assertEqual(audit(values), [])

    def test_foreign_workspace_record_fails_closed(self):
        values = self.services(extra=[{"service": {"id": "srv-mirror", "ownerId": "tea-other",
            "name": "living-archive-backend-mirror", "suspended": "not_suspended"}}])
        self.assertTrue(any("different workspace" in error for error in audit(values)))

    def test_duplicate_service_name_fails_closed(self):
        values = self.services(extra=[{"service": {"id": "srv-duplicate", "ownerId": WORKSPACE_ID,
            "name": "living-archive-backend", "suspended": "not_suspended"}}])
        self.assertTrue(any("duplicate service name" in error for error in audit(values)))

    def test_missing_service_id_fails_closed(self):
        values = self.services()
        values[0]["service"].pop("id")
        self.assertTrue(any("stable service ID missing" in error for error in audit(values)))

    def test_duplicate_service_id_fails_closed(self):
        values = self.services()
        values[1]["service"]["id"] = values[0]["service"]["id"]
        self.assertTrue(any("duplicate service ID" in error for error in audit(values)))


    def test_missing_suspended_field_fails_closed(self):
        values = self.services()
        values[0]["service"].pop("suspended")
        self.assertTrue(any("missing or invalid" in error for error in audit(values)))

    def test_boolean_suspended_field_fails_closed(self):
        values = self.services()
        values[0]["service"]["suspended"] = False
        self.assertTrue(any("missing or invalid" in error for error in audit(values)))

    def test_malformed_service_wrapper_fails_closed(self):
        values = self.services()
        values[0]["service"] = None
        self.assertTrue(any("Malformed service record" in error for error in audit(values)))

    def test_malformed_top_level_record_fails_closed(self):
        values = self.services()
        values.append("not-a-service-dict")
        self.assertTrue(any("Malformed service record" in error for error in audit(values)))

    def test_pagination_fetches_all_pages_and_workspace_filter(self):
        first = [{"service": {"id": "srv-one", "ownerId": WORKSPACE_ID, "name": "service-one"}, "cursor": "page-two"}]
        second = [{"service": {"id": "srv-two", "ownerId": WORKSPACE_ID, "name": "service-two"}}]
        opener = Mock(side_effect=[Response(first), Response(second)])
        values = fetch_services("test-key", opener=opener)
        self.assertEqual(len(values), 2)
        self.assertEqual(opener.call_count, 2)
        first_query = parse_qs(urlparse(opener.call_args_list[0].args[0].full_url).query)
        second_query = parse_qs(urlparse(opener.call_args_list[1].args[0].full_url).query)
        self.assertEqual(first_query["ownerId"], [WORKSPACE_ID])
        self.assertEqual(second_query["ownerId"], [WORKSPACE_ID])
        self.assertEqual(second_query["cursor"], ["page-two"])

    def test_api_response_outside_workspace_fails_closed(self):
        payload = [{"service": {"id": "srv-foreign", "ownerId": "tea-other", "name": "foreign"}}]
        with self.assertRaisesRegex(RuntimeError, "outside configured workspace"):
            fetch_services("test-key", opener=Mock(return_value=Response(payload)))

    def test_repeated_pagination_cursor_fails(self):
        pages = [Response([{"service": {"ownerId": WORKSPACE_ID}, "cursor": "loop"}]),
                 Response([{"service": {"ownerId": WORKSPACE_ID}, "cursor": "loop"}])]
        with self.assertRaisesRegex(RuntimeError, "repeated a pagination cursor"):
            fetch_services("test-key", opener=Mock(side_effect=pages))


if __name__ == "__main__":
    unittest.main()
