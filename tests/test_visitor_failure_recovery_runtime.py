from __future__ import annotations

import importlib.util
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
MODULE_PATH = ROOT / "visitor_failure_recovery.py"


def _load_recovery_module():
    spec = importlib.util.spec_from_file_location("visitor_failure_recovery_runtime", MODULE_PATH)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_terminal_recovery_returns_nonempty_bounded_message_and_basis_for_generic_query():
    recovery = _load_recovery_module().compose_visitor_failure_recovery(
        "How can a community make fair decisions when members disagree?"
    )
    assert isinstance(recovery, dict)
    assert recovery["response"].strip()
    assert recovery["basis_explanation"].strip()
    assert "no substantive answer" in recovery["basis_explanation"].casefold()


def test_terminal_recovery_transformation_rebranding_branch_has_explicit_source_limitation():
    recovery = _load_recovery_module().compose_visitor_failure_recovery(
        "How can we tell whether transformation is genuine or just rebranding?"
    )
    assert recovery["response"].strip()
    assert "no Living Archive source attribution is claimed" in recovery["basis_explanation"]
    assert "destination does not substantiate" in recovery["basis_explanation"]


def test_terminal_recovery_never_claims_archive_source_in_response_or_basis():
    recovery = _load_recovery_module().compose_visitor_failure_recovery(
        "Explain a useful approach to institutional accountability."
    )
    combined = (recovery["response"] + " " + recovery["basis_explanation"]).casefold()
    assert "living archive has been searched successfully" in combined
    assert "living archive attribution is claimed" in combined
