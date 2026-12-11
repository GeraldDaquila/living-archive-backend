"""Forensic guard: ensure pytest imports the repository's real top-level modules.

These checks intentionally fail with module provenance details instead of allowing
missing APIs to masquerade as ordinary implementation regressions.
"""
import importlib
from pathlib import Path
import sys


def _describe(module):
    spec = getattr(module, "__spec__", None)
    return {
        "name": getattr(module, "__name__", None),
        "file": getattr(module, "__file__", None),
        "spec_origin": getattr(spec, "origin", None),
        "loader": repr(getattr(spec, "loader", None)),
        "package": getattr(module, "__package__", None),
        "path": list(getattr(module, "__path__", []) or []),
        "sys_path": list(sys.path),
    }


def _assert_repo_module(name, expected_symbols):
    module = importlib.import_module(name)
    expected_file = (Path(__file__).resolve().parents[1] / f"{name}.py").resolve()
    actual_file = getattr(module, "__file__", None)
    provenance = _describe(module)
    assert actual_file and Path(actual_file).resolve() == expected_file, (
        f"{name} resolved to unexpected module source; provenance={provenance}"
    )
    missing = [symbol for symbol in expected_symbols if not hasattr(module, symbol)]
    assert not missing, (
        f"{name} loaded from expected source but missing {missing}; provenance={provenance}"
    )
    return module


def test_use_core_import_provenance_and_lazy_embedding_contract():
    module = _assert_repo_module(
        "use_core",
        (
            "_get_embedding_model",
            "embedding_model",
            "_parse_onnx_cpu_mem_arena_enabled",
            "EMBEDDING_ENABLE_CPU_MEM_ARENA",
        ),
    )
    assert module.embedding_model is None or hasattr(module.embedding_model, "embed")


def test_safety_cross_instance_import_provenance_and_api():
    _assert_repo_module(
        "safety_cross_instance",
        (
            "PRIMARY_PATH",
            "MIRROR_PATH",
            "_SYNTHETIC_STATE",
            "_SYNTHETIC_QUESTION",
            "build_opener",
            "_valid_mirror_url",
            "_enabled_primary",
            "register_safety_cross_instance_routes",
        ),
    )
