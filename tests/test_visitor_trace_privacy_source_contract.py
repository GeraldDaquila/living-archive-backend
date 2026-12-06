"""Source contract: internal Gold Star/provider traces must not reach visitor JSON."""
from pathlib import Path
import ast
import unittest


MAIN_PATH = Path(__file__).resolve().parents[1] / "main.py"


class VisitorTracePrivacySourceContract(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.source = MAIN_PATH.read_text(encoding="utf-8")
        cls.tree = ast.parse(cls.source)
        cls.boundary = next(
            node for node in cls.tree.body
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef))
            and node.name == "_guide_outer_visitor_response_boundary"
        )
        cls.boundary_source = ast.get_source_segment(cls.source, cls.boundary)

    def test_internal_trace_fields_are_removed_at_outer_visitor_boundary(self):
        for field in (
            "_gold_star_adjudication_trace",
            "_gold_star_provider_candidate_matches_payload",
            "provider_route_trace",
        ):
            self.assertIn(f'safe_payload.pop("{field}", None)', self.boundary_source)

    def test_trace_is_emitted_to_internal_lifecycle_telemetry_before_redaction(self):
        emission = self.boundary_source.index(
            '"gold_star_final_delivery_trace"'
        )
        redaction = self.boundary_source.index(
            'safe_payload.pop("provider_route_trace", None)'
        )
        self.assertLess(emission, redaction)
        for field in (
            "candidate_ids",
            "selected_candidate_ids",
            "reasoning_discipline_ids",
            "final_delivery_status",
        ):
            self.assertIn(f"{field}=", self.boundary_source)

    def test_trace_redaction_precedes_final_visitor_json_serialization(self):
        redaction = self.boundary_source.index(
            'safe_payload.pop("provider_route_trace", None)'
        )
        serialization = self.boundary_source.index(
            "encoded = json.dumps("
        )
        self.assertLess(redaction, serialization)

    def test_request_correlation_and_response_provenance_are_not_redacted(self):
        self.assertIn('safe_payload["request_correlation_id"]', self.boundary_source)
        self.assertIn('"response_provenance"', self.boundary_source)
        self.assertIn('"build_provenance"', self.boundary_source)

    def test_terminal_ledger_uses_post_redaction_delivered_payload(self):
        redaction = self.boundary_source.index(
            'safe_payload.pop("provider_route_trace", None)'
        )
        terminal_payload = self.boundary_source.index(
            "_gold_star_terminal_payload = dict(safe_payload)"
        )
        serialization = self.boundary_source.index("encoded = json.dumps(")
        self.assertLess(redaction, terminal_payload)
        self.assertLess(terminal_payload, serialization)
        self.assertIn('"gold_star_final_delivery_trace"', self.boundary_source)


if __name__ == "__main__":
    unittest.main()
