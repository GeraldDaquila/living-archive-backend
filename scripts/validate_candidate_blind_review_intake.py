#!/usr/bin/env python3
"""Check paired evidence-package consistency before blind review preparation.

IMPORTANT LIMITATION: JSON fields claiming invocation, receipt verification, lane
identity, or hashes are self-asserted by the package. This validator checks
internal consistency only; it cannot establish that a real provider/model was
invoked or authenticate a receipt. A passing result is NOT trusted capture
provenance, review authorization, answer quality, or candidate efficacy.
The unblinding key is intentionally not an input.
"""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
from typing import Any


def sha256(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def _obj(value: Any) -> dict:
    return value if isinstance(value, dict) else {}


def validate_packages(evidence: dict, blind: dict) -> list[str]:
    errors: list[str] = []
    if evidence.get("semantic_certification") is not False:
        errors.append("evidence_must_explicitly_withhold_semantic_certification")
    if blind.get("blind") is not True:
        errors.append("review_package_not_marked_blind")
    cases = evidence.get("cases")
    review_cases = blind.get("cases")
    if not isinstance(cases, list) or not cases:
        return errors + ["evidence_cases_missing"]
    if not isinstance(review_cases, list):
        return errors + ["blind_review_cases_missing"]
    evidence_by_id = {str(_obj(c).get("case_id") or ""): c for c in cases}
    review_by_id = {str(_obj(c).get("case_id") or ""): c for c in review_cases}
    if "" in evidence_by_id or "" in review_by_id:
        errors.append("case_id_missing")
    if set(evidence_by_id) != set(review_by_id):
        errors.append("evidence_and_blind_case_sets_differ")
    if len(evidence_by_id) != len(cases) or len(review_by_id) != len(review_cases):
        errors.append("duplicate_case_id")
    expected_provider = str(evidence.get("provider") or "")
    expected_model = str(evidence.get("model") or "")
    if not expected_provider or not expected_model:
        errors.append("capture_provider_model_missing")
    for case_id in sorted(set(evidence_by_id) & set(review_by_id)):
        case = _obj(evidence_by_id[case_id])
        review = _obj(review_by_id[case_id])
        acceptance = _obj(case.get("acceptance"))
        if acceptance.get("passed") is not True:
            errors.append(f"{case_id}:capture_acceptance_not_passed")
        if acceptance.get("capture_integrity_passed") is not True:
            errors.append(f"{case_id}:capture_integrity_not_explicitly_passed")
        if acceptance.get("capture_integrity_failures") not in ([], None):
            errors.append(f"{case_id}:capture_integrity_failures_present")
        if acceptance.get("semantic_application_certified") is not False:
            errors.append(f"{case_id}:semantic_certification_not_withheld")
        if str(case.get("provider") or "") != expected_provider or str(case.get("model") or "") != expected_model:
            errors.append(f"{case_id}:case_lane_differs_from_capture_lane")
        arms = {}
        for arm_name in ("control", "treatment"):
            arm = _obj(case.get(arm_name))
            answer = str(arm.get("response") or "").strip()
            if not answer:
                errors.append(f"{case_id}:{arm_name}:answer_missing")
            if answer.casefold() in {"blind answer x sample", "blind answer y sample", "placeholder", "sample answer"}:
                errors.append(f"{case_id}:{arm_name}:placeholder_answer")
            if arm.get("http_status") != 200 or arm.get("ok") is not True or arm.get("llm_invoked") is not True:
                errors.append(f"{case_id}:{arm_name}:visitor_generation_not_valid")
            if arm.get("provider") != expected_provider or arm.get("model") != expected_model:
                errors.append(f"{case_id}:{arm_name}:provider_model_mismatch")
            provenance = _obj(arm.get("response_provenance"))
            if provenance.get("llm_invoked") is not True or str(provenance.get("class") or "").casefold() not in {"llm", "language_model", "model_generation"}:
                errors.append(f"{case_id}:{arm_name}:response_provenance_not_verified_model_generation")
            route_source = str(arm.get("route_source") or "").casefold()
            if not route_source or any(marker in route_source for marker in ("fallback", "recovery", "registry", "deterministic")):
                errors.append(f"{case_id}:{arm_name}:fallback_or_unverified_route_source")
            receipt = _obj(arm.get("provider_route_receipt"))
            if receipt.get("verified") is not True or not str(receipt.get("invocation_id") or ""):
                errors.append(f"{case_id}:{arm_name}:verified_invocation_receipt_missing")
            if receipt.get("provider") != expected_provider or receipt.get("model") != expected_model:
                errors.append(f"{case_id}:{arm_name}:receipt_lane_mismatch")
            if receipt.get("route_response_present") is not True:
                errors.append(f"{case_id}:{arm_name}:receipt_answer_absent")
            route_hash = str(receipt.get("route_response_sha256") or "")
            final_hash = str(arm.get("final_response_sha256") or "")
            if not route_hash or route_hash != final_hash or final_hash != sha256(answer):
                errors.append(f"{case_id}:{arm_name}:provider_output_answer_hash_mismatch")
            arms[arm_name] = answer
        responses = _obj(review.get("responses"))
        blind_answers = [str(responses.get("A") or "").strip(), str(responses.get("B") or "").strip()]
        if not all(blind_answers):
            errors.append(f"{case_id}:blind_response_missing")
        if sorted(blind_answers) != sorted([arms.get("control", ""), arms.get("treatment", "")]):
            errors.append(f"{case_id}:blind_answers_do_not_match_captured_pair")
        if review.get("question") != case.get("question"):
            errors.append(f"{case_id}:review_question_mismatch")
    return errors


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--evidence", type=Path, required=True)
    parser.add_argument("--blind-review", type=Path, required=True)
    args = parser.parse_args()
    evidence = json.loads(args.evidence.read_text(encoding="utf-8"))
    blind = json.loads(args.blind_review.read_text(encoding="utf-8"))
    errors = validate_packages(evidence, blind)
    result = {
        "status": "PACKAGE_CONSISTENCY_VALID_PROVENANCE_UNVERIFIED" if not errors else "PACKAGE_CONSISTENCY_REJECTED",
        "case_count": len(evidence.get("cases", [])) if isinstance(evidence.get("cases"), list) else 0,
        "errors": errors,
        "trusted_capture_provenance_verified": False,
        "semantic_quality_or_efficacy_certified": False,
        "review_authorized": False,
        "unblinding_key_used": False,
    }
    print(json.dumps(result, indent=2))
    return 0 if not errors else 1


if __name__ == "__main__":
    raise SystemExit(main())
