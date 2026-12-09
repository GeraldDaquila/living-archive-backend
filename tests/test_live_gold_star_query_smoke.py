"""Unit tests for the live Gold Star visitor-query smoke contracts."""
from __future__ import annotations

import importlib.util
import json
import sys
from pathlib import Path

import pytest


ROOT = Path(__file__).resolve().parents[1]
MODULE_PATH = ROOT / "scripts" / "live_gold_star_query_smoke.py"


@pytest.fixture(scope="module")
def smoke_module(monkeypatch_module):
    monkeypatch_module.setenv("PRIMARY_URL", "https://primary.invalid")
    monkeypatch_module.setenv("MIRROR_URL", "https://mirror.invalid")
    spec = importlib.util.spec_from_file_location("live_gold_star_query_smoke", MODULE_PATH)
    module = importlib.util.module_from_spec(spec)
    assert spec and spec.loader
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


@pytest.fixture
def monkeypatch_module():
    from _pytest.monkeypatch import MonkeyPatch

    patch = MonkeyPatch()
    yield patch
    patch.undo()


def _approved_payload(module):
    return {
        "ok": True,
        "response": module.PHILIPPINES_EXPECTED,
        "doorway_title": module.PHILIPPINES_EXPECTED_DOORWAY["title"],
        "doorway_url": module.PHILIPPINES_EXPECTED_DOORWAY["url"],
    }


def test_philippines_exact_case_requires_approved_doorway(smoke_module):
    payload = _approved_payload(smoke_module)
    assert smoke_module.validate_case("primary", "philippines", payload) == module_answer(smoke_module)


def test_philippines_exact_case_rejects_missing_doorway(smoke_module):
    payload = _approved_payload(smoke_module)
    payload["doorway_title"] = None
    with pytest.raises(AssertionError, match="doorway drift"):
        smoke_module.validate_case("primary", "philippines", payload)


def test_philippines_exact_case_rejects_superseded_or_wrong_url(smoke_module):
    payload = _approved_payload(smoke_module)
    payload["doorway_title"] = smoke_module.PHILIPPINES_FIXTURE["observed_doorway_title"]
    payload["doorway_url"] = "https://geralddaquila.com/2025/06/05/matriarchy-in-the-shadows-unraveling-gender-dynamics-in-the-philippines/"
    with pytest.raises(AssertionError, match="doorway drift"):
        smoke_module.validate_case("mirror", "philippines_paraphrase", payload)


def module_answer(module):
    return module.PHILIPPINES_EXPECTED
