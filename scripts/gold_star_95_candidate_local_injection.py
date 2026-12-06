"""Candidate-local Gold Star #95 prompt injection helpers for offline QA.

Loads the reviewed structural reasoning JSON as evaluation-only material.
Never mutates the registry or enables runtime transfer.
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_CANDIDATE_PATH = ROOT / "docs" / "qa" / "candidate_structural_reasoning" / "system_responsibility_boundary_structural_reasoning_v1.json"


def sha256_text(value: str) -> str:
    return hashlib.sha256(value.encode("utf-8")).hexdigest()


def load_candidate(path: Path = DEFAULT_CANDIDATE_PATH) -> dict[str, Any]:
    raw = Path(path).read_text(encoding="utf-8")
    candidate = json.loads(raw)
    if not isinstance(candidate, dict):
        raise ValueError("Candidate contract must be a JSON object.")
    governance = candidate.get("governance") or {}
    if governance.get("runtime_injection") is not False:
        raise ValueError("Candidate must remain explicitly runtime-disabled.")
    if governance.get("runtime_transfer") is not False:
        raise ValueError("Candidate must remain explicitly transfer-disabled.")
    record = candidate.get("candidate") or {}
    sequence = record.get("structural_sequence")
    discipline = str(record.get("transferable_discipline") or "").strip()
    abstention = str(record.get("abstention_boundary") or "").strip()
    if not isinstance(sequence, list) or not sequence:
        raise ValueError("Candidate requires a non-empty candidate.structural_sequence list.")
    lines = ([discipline] if discipline else [])
    lines.extend(str(item).strip() for item in sequence if str(item).strip())
    if abstention:
        lines.append("Scope and abstention boundary: " + abstention)
    if not lines:
        raise ValueError("Candidate contract contains no usable reasoning statements.")
    instruction = (
        "CANDIDATE-LOCAL STRUCTURAL REASONING GUIDANCE (evaluation only; not an exact answer):\\n"
        + "\\n".join(f"- {line}" for line in lines)
    )
    return {
        "candidate_id": str(record.get("candidate_id") or Path(path).stem),
        "candidate_sha256": sha256_text(raw),
        "instruction": instruction,
        "source": candidate,
    }


def candidate_arm_kwargs(base_kwargs: dict[str, Any], *, arm: str, candidate: dict[str, Any]) -> dict[str, Any]:
    """Copy shared composition kwargs and add only treatment candidate instruction."""
    normalized = str(arm).strip().casefold()
    if normalized not in {"control", "treatment"}:
        raise ValueError("arm must be control or treatment")
    result = dict(base_kwargs)
    result["has_gold_star_guidance"] = True
    result["gold_star_quality_instruction"] = (
        candidate["instruction"] if normalized == "treatment" else ""
    )
    return result


def verify_candidate_pair(builder, question: str, base_kwargs: dict[str, Any], candidate: dict[str, Any]) -> dict[str, str]:
    """Build both prompts and prove shared baseline plus treatment-only exposure."""
    control_kwargs = candidate_arm_kwargs(base_kwargs, arm="control", candidate=candidate)
    treatment_kwargs = candidate_arm_kwargs(base_kwargs, arm="treatment", candidate=candidate)
    control = builder(question, **control_kwargs)
    treatment = builder(question, **treatment_kwargs)
    shared_base_kwargs = dict(base_kwargs)
    shared_base_kwargs["has_gold_star_guidance"] = True
    shared_base_kwargs["gold_star_quality_instruction"] = ""
    shared_base = builder(question, **shared_base_kwargs)
    if control != shared_base:
        raise AssertionError("Control arm differs from the shared non-candidate baseline.")
    if candidate["instruction"] not in treatment:
        raise AssertionError("Treatment prompt does not contain the candidate contract.")
    if candidate["instruction"] in control:
        raise AssertionError("Control prompt contains candidate contract.")
    return {
        "candidate_id": candidate["candidate_id"],
        "candidate_sha256": candidate["candidate_sha256"],
        "control_prompt_sha256": sha256_text(control),
        "treatment_prompt_sha256": sha256_text(treatment),
        "shared_base_prompt_sha256": sha256_text(shared_base),
        "candidate_only_difference_verified": "true",
    }
