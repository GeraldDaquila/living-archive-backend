import unittest
from unittest.mock import Mock

from render_account_inventory_audit import EXPECTED, audit, fetch_services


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
        for name, status in EXPECTED.items():
            if name in missing:
                continue
            values.append({"service": {"name": name, "suspended": overrides.get(name, status)}})
        values.extend(extra or [])
        return values

    def test_expected_inventory_and_states_pass(self):
        self.assertEqual(audit(self.services()), [])

    def test_unapproved_living_archive_runtime_fails(self):
        failures = audit(self.services(extra=[{"service": {"name": "living-archive-new-preview", "suspended": "not_suspended"}}]))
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

    def test_non_living_archive_services_are_ignored(self):
        values = self.services(extra=[{"service": {"name": "mini-use-payhip", "suspended": "not_suspended"}}])
        self.assertEqual(audit(values), [])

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

    def test_pagination_fetches_all_pages(self):
        first = [{"service": {"name": "service-one"}, "cursor": "page-two"}]
        second = [{"service": {"name": "service-two"}}]
        opener = Mock(side_effect=[Response(first), Response(second)])
        values = fetch_services("test-key", opener=opener)
        self.assertEqual(len(values), 2)
        self.assertEqual(opener.call_count, 2)
        self.assertIn("cursor=page-two", opener.call_args_list[1].args[0].full_url)

    def test_repeated_pagination_cursor_fails(self):
        pages = [Response([{"cursor": "loop"}]), Response([{"cursor": "loop"}])]
        with self.assertRaisesRegex(RuntimeError, "repeated a pagination cursor"):
            fetch_services("test-key", opener=Mock(side_effect=pages))


if __name__ == "__main__":
    unittest.main()
