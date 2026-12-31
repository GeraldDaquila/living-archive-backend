"""Source-grounding contract for T4 Codex/public-translation questions.

A deterministic explanation of source hierarchy is not evidence by itself.
This module requires the canonical Constitutional Retrieval Protocol and
Constitutional Register bodies before a visitor answer may be attributed to
the Living Archive. It never certifies semantic entailment.
"""
from __future__ import annotations

import re
from typing import Any, Mapping

_ALLOWED_HOST = "geralddaquila.com"
_PROTOCOL_URL = "https://geralddaquila.com/constitutional-retrieval-protocol/"
_REGISTER_URL = "https://geralddaquila.com/living-archive-constitutional-register/"


def is_t4_source_precedence_question(question: Any) -> bool:
    text = re.sub(r"\s+", " ", str(question or "")).strip().casefold()
    return bool(
        re.search(r"\bt4\b", text)
        and re.search(r"\b(?:codex|codices)\b", text)
        and re.search(r"\b(?:public explanation|living archive|translation)\b", text)
        and re.search(r"\b(?:differ|discrepancy|conflict|which source governs|governs)\b", text)
    )


def build_t4_source_precedence_retrieval_query(question: Any) -> str:
    """Expand retrieval with the Archive's governing source-hierarchy documents."""
    current = str(question or "").strip()
    if not is_t4_source_precedence_question(current):
        return ""
    return (
        current[:600]
        + " | retrieve the Constitutional Retrieval Protocol, its primary constitutional "
        "sources and translation-after-recovery rules, and the Living Archive Constitutional "
        "Register's distinction between constitutional source corpus and public translation. "
        "Retrieve the exact canonical source bodies, not only related links."
    )[:1600]


def select_t4_source_precedence_evidence(documents: Any) -> list[dict[str, Any]]:
    """Return only the two canonical source bodies needed to support the hierarchy."""
    if not isinstance(documents, (list, tuple)):
        return []
    selected: dict[str, dict[str, Any]] = {}
    for item in documents:
        if not isinstance(item, Mapping):
            continue
        title = str(item.get("title") or "").strip()
        url = str(item.get("url") or item.get("canonical_url") or "").strip()
        body = str(item.get("content") or item.get("text") or item.get("excerpt") or "").strip()
        if not title or not body or not url.startswith("https://"):
            continue
        host = url.split("/", 3)[2].split(":", 1)[0].casefold()
        if host not in {_ALLOWED_HOST, "www." + _ALLOWED_HOST}:
            continue
        normalized_title = re.sub(r"\s+", " ", title).casefold()
        normalized_body = re.sub(r"\s+", " ", body).casefold()
        if (
            url.casefold().rstrip("/") == _PROTOCOL_URL.casefold().rstrip("/")
            and "constitutional retrieval protocol" in normalized_title
            and "primary constitutional sources" in normalized_body
            and "dedicated constitutional codices" in normalized_body
            and "translation after recovery" in normalized_body
        ):
            selected["protocol"] = {
                "title": title, "url": url, "content": body,
            }
        elif (
            url.casefold().rstrip("/") == _REGISTER_URL.casefold().rstrip("/")
            and "living archive constitutional register" in normalized_title
            and "does not replace those writings" in normalized_body
            and "constitutional source corpus" in normalized_body
            and "public vocabulary" in normalized_body
        ):
            selected["register"] = {
                "title": title, "url": url, "content": body,
            }
    if set(selected) != {"protocol", "register"}:
        return []
    return [selected["protocol"], selected["register"]]


def build_t4_source_precedence_answer_basis(documents: Any) -> dict[str, str]:
    """Attribute only when both required canonical source bodies are present."""
    selected = select_t4_source_precedence_evidence(documents)
    if len(selected) == 2:
        return {
            "kind": "archive_supported",
            "label": "Supported by canonical Living Archive sources",
            "explanation": (
                "The source hierarchy is grounded in the retrieved Constitutional "
                "Retrieval Protocol and Living Archive Constitutional Register. "
                "The evidence supports the source hierarchy and translation method; "
                "it does not certify the meaning of an unspecified Codex passage."
            ),
        }
    return {
        "kind": "method_explanation",
        "label": "Evidence and source-authority method",
        "explanation": (
            "The answer explains the method but the two required canonical source "
            "bodies were not both retrieved. It is not attributed to the Living Archive."
        ),
    }


__all__ = [
    "is_t4_source_precedence_question",
    "build_t4_source_precedence_retrieval_query",
    "select_t4_source_precedence_evidence",
    "build_t4_source_precedence_answer_basis",
]
