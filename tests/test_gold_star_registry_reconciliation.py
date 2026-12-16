"""Fail-closed tests for canonical/secondary Gold Star registry reconciliation."""
from __future__ import annotations

import importlib.util
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts/qa/validate_gold_star_registry_reconciliation.py"


def run_validator() -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [sys.executable, str(SCRIPT)],
        cwd=ROOT,
        text=True,
        capture_output=True,
        check=False,
    )


def test_source_derived_reconciliation_snapshot_passes():
    result = run_validator()
    assert result.returncode == 0, result.stdout + result.stderr
    assert "REGISTRY RECONCILIATION PASS" in result.stdout
    assert "canonical-approved absent secondary: 44" in result.stdout
    assert "secondary-approved absent canonical: 13" in result.stdout


def test_validator_rejects_duplicate_ids_in_either_ledger():
    spec = importlib.util.spec_from_file_location("registry_reconciliation", SCRIPT)
    module = importlib.util.module_from_spec(spec)
    assert spec and spec.loader
    spec.loader.exec_module(module)
    try:
        module.index({"records": [
            {"benchmark_id": "same", "status": "candidate"},
            {"benchmark_id": "same", "status": "approved"},
        ]}, "fixture")
    except SystemExit as exc:
        assert "duplicate benchmark_id" in str(exc)
    else:
        raise AssertionError("duplicate IDs must fail closed")


def test_canonical_ledger_remains_authoritative_and_secondary_historical_snapshot():
    canonical = json.loads((ROOT / "docs/qa/gold_standard_registry.json").read_text())
    secondary = json.loads((ROOT / "docs/qa/gold_star_registry.json").read_text())
    assert canonical["authority"].startswith("Version-controlled Git source")
    assert canonical["registry_status"] == "RECOVERY_IN_PROGRESS"
    assert len(canonical["records"]) == canonical["integrity_audit"]["registry_record_count"]
    assert len(secondary["records"]) == 259
    assert canonical["records"] is not secondary["records"]


def test_workflow_runs_validator_and_contract_test():
    workflow = (ROOT / ".github/workflows/gold-star-registry-reconciliation.yml").read_text()
    assert "python scripts/qa/validate_gold_star_registry_reconciliation.py" in workflow
    assert "tests/test_gold_star_registry_reconciliation.py" in workflow
    assert "RECONCILIATION_REQUIRED_NOT_AUTOMATICALLY_MERGED" in (
        SCRIPT.read_text()
    )


def test_historical_snapshot_remains_immutable_while_current_canonical_inventory_advances():
    canonical = json.loads((ROOT / "docs/qa/gold_standard_registry.json").read_text())
    snapshot = json.loads((ROOT / "docs/qa/gold_star_registry_reconciliation_audit_2026-12-15.json").read_text())
    candidate = next(
        item for item in canonical["records"]
        if item["benchmark_id"] == "general-guide-responsibility-capacity-gold-star-2026-12-16"
    )
    assert snapshot["audit_date"] == "2026-12-15"
    assert snapshot["canonical_record_count"] == 289
    assert len(canonical["records"]) == 291
    assert candidate["status"] == "USER_APPROVED_GOLD_STANDARD"
    assert candidate["quality_adjudication"]["status"] == "PASS_GOLD_STAR_QUALITY_REVIEW"
    assert "independent_quality_review_status" not in candidate
