import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "docs/qa/gold_standard_registry.json"
PROJECTION = ROOT / "docs/qa/gold_star_registry.json"
GENERATOR = ROOT / "scripts/generate_gold_star_runtime_projection.py"


def test_runtime_registry_is_deterministic_projection_of_canonical_source():
    subprocess.run([sys.executable, str(GENERATOR), "--check"], cwd=ROOT, check=True)
    canonical = json.loads(SOURCE.read_text(encoding="utf-8"))
    runtime = json.loads(PROJECTION.read_text(encoding="utf-8"))
    assert runtime == canonical
    assert runtime["records"] == canonical["records"]


def test_projection_generator_check_fails_on_drift(tmp_path):
    original = PROJECTION.read_text(encoding="utf-8")
    try:
        PROJECTION.write_text(original + " ", encoding="utf-8")
        result = subprocess.run(
            [sys.executable, str(GENERATOR), "--check"],
            cwd=ROOT, capture_output=True, text=True,
        )
        assert result.returncode != 0
        assert "projection drift" in result.stderr
    finally:
        PROJECTION.write_text(original, encoding="utf-8")
