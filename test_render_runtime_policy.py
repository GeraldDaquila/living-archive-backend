import tempfile
import unittest
from pathlib import Path

from render_runtime_policy import validate_render_declarations


class RenderRuntimePolicyTests(unittest.TestCase):
    def make_repo(self, files):
        temp = tempfile.TemporaryDirectory()
        root = Path(temp.name)
        for name, body in files.items():
            (root / name).write_text(body, encoding="utf-8")
        self.addCleanup(temp.cleanup)
        return root

    def test_accepts_single_free_use2_mirror_declaration(self):
        root = self.make_repo({"render.yaml": "services:\n  - type: web\n    name: living-archive-backend-mirror\n    plan: free\n    branch: gold-star-v2-complete-architecture\n"})
        self.assertEqual(validate_render_declarations(root), [])

    def test_rejects_extra_qa_blueprint(self):
        root = self.make_repo({
            "render.yaml": "services:\n  - type: web\n    name: living-archive-backend-mirror\n    plan: free\n    branch: mirror-branch\n",
            "render-qa.yaml": "services:\n  - type: web\n    name: living-archive-qa\n",
        })
        self.assertTrue(any("Unexpected Render Blueprint" in e for e in validate_render_declarations(root)))

    def test_rejects_candidate_or_review_service_names(self):
        root = self.make_repo({"render.yaml": "services:\n  - type: web\n    name: living-archive-review-candidate\n    plan: free\n    branch: review\n"})
        self.assertTrue(validate_render_declarations(root))

    def test_rejects_main_branch_blueprint(self):
        root = self.make_repo({"render.yaml": "services:\n  - type: web\n    name: living-archive-backend-mirror\n    plan: free\n    branch: main\n"})
        self.assertTrue(any("must not deploy main" in e for e in validate_render_declarations(root)))


if __name__ == "__main__":
    unittest.main()
