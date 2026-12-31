"""Canonical source evidence for regenerative-land-practice calibration answers."""
from __future__ import annotations

import re
from typing import Any, Mapping

_GUIDE_URL = "https://geralddaquila.com/applied-stewardship/applied-stewardship2/"
_VOLUME_I_URL = "https://geralddaquila.com/applied-stewardship/volume-i-regenerative-land-food-systems/"


def is_regenerative_land_practice_question(question: Any) -> bool:
    text = re.sub(r"\s+", " ", str(question or "")).strip().casefold()
    return bool(
        re.search(r"\bregenerative land practices\b", text)
        and re.search(r"\bcommunity\b", text)
        and re.search(r"\b(?:actionable plan|priorities|resources)\b", text)
    )


def build_regenerative_land_practice_retrieval_query(question: Any) -> str:
    current = str(question or "").strip()
    if not is_regenerative_land_practice_question(current):
        return ""
    return (
        current[:600]
        + " | retrieve the Applied Stewardship Field Guides and Volume I Regenerative Land "
        "and Food Systems exact canonical source bodies: soil regeneration, compost systems, "
        "no-dig bed architecture, companion planting, biodiversity, ecological nutrient cycling, "
        "nitrogen-fixing guild systems, seasonal rotation planning, and local adaptation to "
        "landscape, climate, culture, and community capacity."
    )[:1600]


def select_regenerative_land_practice_evidence(documents: Any) -> list[dict[str, Any]]:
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
        normalized_title = re.sub(r"\s+", " ", title).casefold()
        normalized_body = re.sub(r"\s+", " ", body).casefold()
        canonical = url.casefold().rstrip("/")
        if (
            canonical == _GUIDE_URL.casefold().rstrip("/")
            and "applied stewardship field guides" in normalized_title
            and "adapt to their own landscapes, climates, cultures, and circumstances" in normalized_body
            and "research-informed guidance" in normalized_body
        ):
            selected["guides"] = {"title": title, "url": url, "content": body}
        elif (
            canonical == _VOLUME_I_URL.casefold().rstrip("/")
            and "volume i" in normalized_title
            and "regenerative land" in normalized_title
            and "soil regeneration" in normalized_body
            and "no-dig bed architecture" in normalized_body
            and "companion planting" in normalized_body
            and "biodiversity" in normalized_body
            and "ecological nutrient cycling" in normalized_body
            and "nitrogen-fixing guild systems" in normalized_body
            and "seasonal rotation planning" in normalized_body
        ):
            selected["volume_i"] = {"title": title, "url": url, "content": body}
    if set(selected) != {"guides", "volume_i"}:
        return []
    return [selected["guides"], selected["volume_i"]]


def build_regenerative_land_practice_answer_basis(documents: Any) -> dict[str, str]:
    selected = select_regenerative_land_practice_evidence(documents)
    if len(selected) == 2:
        return {
            "kind": "archive_supported",
            "label": "Supported by Applied Stewardship Field Guides",
            "explanation": (
                "The practice categories and adaptation boundary are grounded in the "
                "Applied Stewardship Field Guides and Volume I. Site-specific selection "
                "still requires local assessment and community agreement."
            ),
        }
    return {
        "kind": "general_knowledge",
        "label": "General regenerative-planning guidance",
        "explanation": (
            "The answer is not attributed to the Archive because the two required "
            "Applied Stewardship source bodies were not both retrieved."
        ),
    }


__all__ = [
    "is_regenerative_land_practice_question",
    "build_regenerative_land_practice_retrieval_query",
    "select_regenerative_land_practice_evidence",
    "build_regenerative_land_practice_answer_basis",
]
