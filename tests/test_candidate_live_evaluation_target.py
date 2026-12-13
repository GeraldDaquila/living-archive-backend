"""Safety tests for candidate-only live evaluator target selection."""
import importlib.util
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "guide_candidate_live_evaluation.py"
SPEC = importlib.util.spec_from_file_location("candidate_live_eval", SCRIPT)
MODULE = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(MODULE)


def test_accepts_isolated_render_candidate_url():
    assert MODULE.validate_candidate_url("https://my-guide-qa.onrender.com") == "https://my-guide-qa.onrender.com"


def test_rejects_production_primary_and_mirror():
    for url in ("https://living-archive-backend.onrender.com", "https://living-archive-backend-mirror.onrender.com"):
        try:
            MODULE.validate_candidate_url(url)
        except ValueError:
            pass
        else:
            raise AssertionError(f"production target must be rejected: {url}")


def test_rejects_non_https_and_non_render_hosts():
    for url in ("http://my-guide-qa.onrender.com", "https://qa.example.com", "https://my-guide-qa.onrender.com.evil.test"):
        try:
            MODULE.validate_candidate_url(url)
        except ValueError:
            pass
        else:
            raise AssertionError(f"unsafe target must be rejected: {url}")
