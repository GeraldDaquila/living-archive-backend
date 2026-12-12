import unittest
from unittest.mock import Mock

from render_account_inventory_audit import EXPECTED, audit, fetch_services


class Response:
    def __init__(self, payload, link=""):
        import json
        self.body = json.dumps(payload).encode("utf-8")
        self.headers = {"Link": link}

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
        failures = audit(self.services(extra=[{"service": {"name": "living-archive-new-preview", "suspended": False}}]))
        self.assertTrue(any("Unapproved" in failure for failure in failures))

    def test_candidate_resumed_fails(self):
        failures = audit(self.services(overrides={"living-archive-pr2814-quality-floor-candidate": False}))
        self.assertTrue(any("pr2814" in failure and "expected suspended" in failure for failure in failures))

    def test_primary_suspended_fails(self):
        failures = audit(self.services(overrides={"living-archive-backend": True}))
        self.assertTrue(any("living-archive-backend" in failure and "expected suspended" in failure for failure in failures))

    def test_missing_expected_service_fails(self):
        failures = audit(self.services(missing=["living-archive-backend"]))
        self.assertTrue(any("missing" in failure for failure in failures))

    def test_non_living_archive_services_are_ignored(self):
        values = self.services(extra=[{"service": {"name": "mini-use-payhip", "suspended": False}}])
        self.assertEqual(audit(values), [])

    def test_missing_suspended_field_fails_closed(self):
        values = self.services()
        values[0]["service"].pop("suspended")
        self.assertTrue(any("must be a Boolean" in error for error in audit(values)))

    def test_string_suspended_field_fails_closed(self):
        values = self.services()
        values[0]["service"]["suspended"] = "false"
        self.assertTrue(any("must be a Boolean" in error for error in audit(values)))

    def test_malformed_service_wrapper_fails_closed(self):
        values = self.services()
        values[0]["service"] = None
        self.assertTrue(any("Malformed service record" in error for error in audit(values)))

    def test_pagination_fetches_all_pages(self):
        first = self.services()[:2]
        second = self.services()[2:]
        opener = Mock(side_effect=[
            Response(first, '<https://api.render.com/v1/services?limit=100&cursor=page-two>; rel="next"'),
            Response(second),
        ])
        values = fetch_services("test-key", opener=opener)
        self.assertEqual(len(values), 4)
        self.assertEqual(opener.call_count, 2)
        self.assertIn("cursor=page-two", opener.call_args_list[1].args[0].full_url)

    def test_repeated_pagination_cursor_fails(self):
        pages = [
            Response([], '<https://api.render.com/v1/services?limit=100&cursor=loop>; rel="next"'),
            Response([], '<https://api.render.com/v1/services?limit=100&cursor=loop>; rel="next"'),
        ]
        with self.assertRaisesRegex(RuntimeError, "cursor repeated"):
            fetch_services("test-key", opener=Mock(side_effect=pages))


if __name__ == "__main__":
    unittest.main()
