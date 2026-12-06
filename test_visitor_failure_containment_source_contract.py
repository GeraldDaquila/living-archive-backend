"""Source-level contract for the terminal universal visitor failure recovery.

These tests deliberately do not claim to exercise an ASGI request or live provider
failure. They protect the structural wiring and provenance contract until a true
route-level injection harness is available.
"""
import ast
import unittest
from pathlib import Path

ROOT = Path(__file__).parent
MAIN = (ROOT / "main.py").read_text(encoding="utf-8")
RECOVERY = (ROOT / "visitor_failure_recovery.py").read_text(encoding="utf-8")
TREE = ast.parse(MAIN)


def source_segment(node):
    return ast.get_source_segment(MAIN, node) or ""


class VisitorFailureContainmentSourceContractTests(unittest.TestCase):
    def test_recovery_module_returns_response_and_basis(self):
        tree = ast.parse(RECOVERY)
        fn = next(n for n in tree.body if isinstance(n, ast.FunctionDef)
                  and n.name == "compose_visitor_failure_recovery")
        returns = [n for n in ast.walk(fn) if isinstance(n, ast.Return)]
        self.assertTrue(returns)
        for node in returns:
            self.assertIsInstance(node.value, ast.Dict)
            keys = [k.value for k in node.value.keys if isinstance(k, ast.Constant)]
            self.assertIn("response", keys)
            self.assertIn("basis_explanation", keys)

    def test_main_calls_recovery_and_preserves_basis_provenance(self):
        calls = [n for n in ast.walk(TREE) if isinstance(n, ast.Call)
                 and isinstance(n.func, ast.Name)
                 and n.func.id == "compose_visitor_failure_recovery"]
        self.assertTrue(calls, "universal recovery must remain wired into main.py")
        call_parent = next(n for n in ast.walk(TREE) if isinstance(n, ast.Assign)
                           and any(isinstance(t, ast.Name) and t.id == "_visitor_recovery"
                                  for t in n.targets)
                           and isinstance(n.value, ast.Call)
                           and isinstance(n.value.func, ast.Name)
                           and n.value.func.id == "compose_visitor_failure_recovery")
        self.assertEqual(source_segment(call_parent), "_visitor_recovery = compose_visitor_failure_recovery(query)")
        self.assertIn('_visitor_recovery.get("basis_explanation")', MAIN)
        self.assertIn('"class": "visitor_failure_recovery"', MAIN)
        self.assertIn('"provider": "provider_independent_visitor_recovery"', MAIN)
        self.assertIn('"llm_invoked": False', MAIN)
        self.assertIn('"quality_adjusted_llm_eligible": False', MAIN)

    def test_payload_passes_shared_finalizer_before_success_return(self):
        finalizer = "_guide_finalize_visitor_payload(_visitor_payload, query)"
        self.assertIn(finalizer, MAIN)
        self.assertIn('if str(_visitor_payload.get("response") or "").strip():', MAIN)
        self.assertIn('return await _use_send_json(send, _visitor_payload, 200)', MAIN)

    def test_last_resort_is_explicit_non_answer_503(self):
        self.assertIn('"error_type": "basic_inquiry_failure"', MAIN)
        self.assertIn('"response": "The Guide could not complete this question right now.', MAIN)
        self.assertIn('}, 503)', MAIN)

    def test_recovery_does_not_claim_archive_grounding_when_unavailable(self):
        self.assertIn("no Living Archive source", RECOVERY)
        self.assertIn("has been searched successfully", RECOVERY)
        self.assertIn("no Living Archive attribution is claimed", RECOVERY)


if __name__ == "__main__":
    unittest.main()
