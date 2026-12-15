"""Content-bound recovery receipt issuance and validation for visitor delivery."""
from __future__ import annotations
import hashlib
import json
from typing import Any


def _digest(value: str) -> str:
    return hashlib.sha256(value.encode("utf-8")).hexdigest()


def _canonical_query(query: str) -> str:
    return " ".join(str(query or "").split()).casefold()


def issue_recovery_receipt(query: str, payload: dict[str, Any], recovery: dict[str, Any]) -> dict[str, Any]:
    """Issue receipt only after substantive recovery passes shared response floor."""
    answer = str(payload.get("response") or payload.get("answer") or "").strip()
    provenance = payload.get("response_provenance")
    if not answer or not isinstance(provenance, dict):
        raise ValueError("recovery receipt requires answer and provenance")
    receipt = dict(recovery)
    receipt.update({
        "receipt_version": "2",
        "query_sha256": _digest(_canonical_query(query)),
        "answer_sha256": _digest(answer),
        "provenance_sha256": _digest(json.dumps(provenance, sort_keys=True, separators=(",", ":"), ensure_ascii=False)),
        "recovery_kind": str(recovery.get("recovery_kind") or recovery.get("recovery_source") or provenance.get("provider") or "bounded_recovery"),
        "status": "recovered",
        "answer_recovered": True,
    })
    return receipt


def validate_recovery_receipt(query: str, payload: dict[str, Any], receipt: dict[str, Any]) -> bool:
    """Fail closed unless receipt is bound to the exact final answer and provenance."""
    if not isinstance(receipt, dict) or receipt.get("receipt_version") != "2":
        return False
    if receipt.get("status") != "recovered" or receipt.get("answer_recovered") is not True:
        return False
    answer = str(payload.get("response") or payload.get("answer") or "").strip()
    provenance = payload.get("response_provenance")
    if not answer or not isinstance(provenance, dict):
        return False
    return (
        receipt.get("query_sha256") == _digest(_canonical_query(query))
        and receipt.get("answer_sha256") == _digest(answer)
        and receipt.get("provenance_sha256") == _digest(json.dumps(provenance, sort_keys=True, separators=(",", ":"), ensure_ascii=False))
    )
