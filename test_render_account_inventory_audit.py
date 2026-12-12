import unittest
from render_account_inventory_audit import EXPECTED, audit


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


if __name__ == "__main__":
    unittest.main()
