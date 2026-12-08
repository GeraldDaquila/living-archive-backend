"""Exact-match runtime enforcement for approved General Guide standards.

Only records explicitly approved by the user are eligible. Historical
references, recovered responses, candidates, and diagnostic fixtures remain
evaluation or provenance material, not production answer authority.
"""
from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any, Dict, Optional

_REGISTRY_PATH = Path(__file__).resolve().parent / "docs" / "qa" / "gold_standard_registry.json"
_CANONICAL_GOLD_STAR_REGISTRY_PATH = Path(__file__).resolve().parent / "docs" / "qa" / "gold_star_registry.json"
_ELIGIBLE_STATUSES = {
    "USER_APPROVED_GOLD_STANDARD",
    # Explicit release candidates may be served only for exact-query live review.
    # They are deliberately excluded from Gold Star learning and count authority.
    "USER_APPROVED_RELEASE_CANDIDATE",
}


def _normalize_question(value: Any) -> str:
    # Browsers, keyboards, and text pipelines can change typographic apostrophes
    # without changing the visitor's question. Canonicalize those variants so
    # exact approved standards still apply, while keeping matching non-fuzzy.
    text = str(value or "").translate(str.maketrans({
        # Normalize browser/editor dash variants so an exact visitor question
        # cannot bypass an approved release review merely because typography
        # changed in transit.
        "\u2010": "-",  # hyphen
        "\u2011": "-",  # non-breaking hyphen
        "\u2012": "-",  # figure dash
        "\u2013": "-",  # en dash
        "\u2014": "-",  # em dash
        "\u2212": "-",  # minus sign
        "\u2018": "'",
        "\u2019": "'",
        "\u02bc": "'",
        "\uff07": "'",
    }))
    normalized = re.sub(r"\s+", " ", text).strip().casefold()
    # Some browser and transport paths retain harmless terminal whitespace or
    # punctuation variants. Remove terminal punctuation and collapse any
    # whitespace exposed by that removal before exact registry lookup.
    normalized = re.sub(r"[?.!]+$", "", normalized).strip()
    return normalized


def load_approved_standards() -> Dict[str, Dict[str, Any]]:
    """Load exact approved answers and explicitly authorized exact-query release candidates."""
    payload = json.loads(_REGISTRY_PATH.read_text(encoding="utf-8"))
    records = payload.get("records")
    release_candidates = payload.get("exact_query_release_candidates") or []
    # Import only canonical Gold Star records explicitly granted exact-answer authority.
    # Standalone exemplars are never promoted implicitly; matching remains exact only.
    canonical_payload = json.loads(
        _CANONICAL_GOLD_STAR_REGISTRY_PATH.read_text(encoding="utf-8")
    )
    canonical_records = canonical_payload.get("records")
    if not isinstance(canonical_records, list):
        raise ValueError("Canonical Gold Star registry records must be a list.")
    canonical_runtime_records = []
    for canonical_record in canonical_records:
        if not isinstance(canonical_record, dict):
            continue
        capabilities = canonical_record.get("gold_star_capabilities") or {}
        # Exact lookup keeps its existing governed-authority set. All approved
        # Gold Stars are additionally exposed through the separate verbatim
        # asset loader, which can serve exact or strong thematic matches while
        # resolving conflicting exact-query versions conservatively.
        if (
            canonical_record.get("status") == "USER_APPROVED_GOLD_STANDARD"
            and capabilities.get("exact_answer_authority") is True
            and canonical_record.get("runtime_exact_query_authority") is True
            and str(canonical_record.get("query") or "").strip()
            and str(canonical_record.get("expected_response") or "").strip()
        ):
            canonical_runtime_records.append({
                **canonical_record,
                "expected_response": canonical_record["expected_response"],
            })
    records = records + canonical_runtime_records
    if not isinstance(records, list):
        raise ValueError("Gold-standard registry records must be a list.")
    if not isinstance(release_candidates, list):
        raise ValueError("Gold-standard exact-query release candidates must be a list.")
    all_records = records + release_candidates

    records_by_id = {
        str(record.get("benchmark_id") or ""): record
        for record in all_records
        if isinstance(record, dict)
    }
    standards: Dict[str, Dict[str, str]] = {}
    for record in all_records:
        if not isinstance(record, dict) or record.get("status") not in _ELIGIBLE_STATUSES:
            continue
        # A Gold Star may remain an approved structural-learning exemplar while
        # a governed exact-query release candidate temporarily owns its runtime
        # answer. Validate both sides of that explicit relationship and exclude
        # only the predecessor from exact-answer lookup; never demote the Gold Star.
        successor_id = str(record.get("runtime_exact_query_successor") or "").strip()
        if successor_id:
            successor = records_by_id.get(successor_id)
            successor_capabilities = (
                successor.get("gold_star_capabilities") or {}
                if isinstance(successor, dict)
                else {}
            )
            valid_successor = bool(
                isinstance(successor, dict)
                and successor.get("replaces_exact_query_runtime_authority_of")
                    == record.get("benchmark_id")
                and _normalize_question(successor.get("query"))
                    == _normalize_question(record.get("query"))
                and successor.get("status") in _ELIGIBLE_STATUSES
                and successor_capabilities.get("exact_answer_authority") is True
            )
            if not valid_successor:
                raise ValueError(
                    "Gold Star runtime exact-query successor linkage is invalid: "
                    + str(record.get("benchmark_id") or "")
                )
            continue
        capabilities = record.get("gold_star_capabilities") or {}
        if capabilities and not bool(capabilities.get("exact_answer_authority")):
            continue
        question = _normalize_question(record.get("query"))
        answer = str(record.get("expected_response") or "").strip()
        if not question or not answer:
            continue
        raw_doorway = record.get("expected_doorway")
        doorway_status = str(record.get("doorway_status") or "").strip()
        intentionally_none = doorway_status == "INTENTIONALLY_NONE_APPROVED"
        if intentionally_none and raw_doorway is not None:
            raise ValueError(
                "An intentionally-none Gold Standard cannot also declare an expected doorway."
            )
        doorway = raw_doorway or {}
        assertions = record.get("assertions") or []
        legacy_no_doorway_assertion = any(
            (
                "do not attach an unrelated archive doorway or recommendation"
                in str(assertion).casefold()
                and "self-contained factual question" in str(assertion).casefold()
            )
            for assertion in assertions
        )
        explicit_no_canonical_doorway_assertion = any(
            (
                "no canonical doorway url is inferred or invented"
                in str(assertion).casefold()
                and "legacy doorway metadata remains non-authoritative"
                in str(assertion).casefold()
            )
            for assertion in assertions
        )
        legacy_doorway_not_authorized = bool(
            doorway_status == "LEGACY_INCOMPLETE_NOT_APPROVED"
            and raw_doorway is None
            and str(record.get("doorway_note") or "").strip()
            and legacy_no_doorway_assertion
        )
        no_handoff = intentionally_none or legacy_doorway_not_authorized or explicit_no_canonical_doorway_assertion or any(
            "forbids direct page handoff" in str(assertion).casefold()
            for assertion in assertions
        ) or bool(re.search(r"\bdo not send me to another page\b", question))
        doorway_title = "" if no_handoff else str(doorway.get("title") or "")
        doorway_url = None if no_handoff else doorway.get("url")
        doorway_rationale = "" if no_handoff else str(doorway.get("rationale") or "").strip()
        doorway_omission_reason = str(
            record.get("doorway_omission_exception_reason")
            or (record.get("doorway_note") if legacy_doorway_not_authorized else "")
            or (
                "The approved Gold Standard explicitly states that no canonical doorway may be inferred or invented."
                if explicit_no_canonical_doorway_assertion else ""
            )
            or ""
        ).strip()
        if question in standards:
            previous = standards[question]
            if previous["expected_response"] != answer:
                raise ValueError(
                    "Conflicting approved gold-standard answers share an exact question."
                )
            if (
                previous.get("doorway_title", "") != doorway_title
                or previous.get("doorway_url", "") != (str(doorway_url) if doorway_url else "")
                or previous.get("doorway_rationale", "") != doorway_rationale
                or bool(previous.get("forbids_doorway")) != no_handoff
                or previous.get("doorway_omission_exception_reason", "")
                    != (str(record.get("doorway_omission_exception_reason") or "").strip() if no_handoff else "")
            ):
                raise ValueError(
                    "Conflicting approved gold-standard doorways share an exact question."
                )
            continue
        standards[question] = {
            "expected_response": answer,
            "benchmark_id": str(record.get("benchmark_id") or ""),
            "status": str(record.get("status") or ""),
            "reasoning_family": str(capabilities.get("reasoning_family") or record.get("reasoning_family") or ""),
            "known_theme": str(record.get("known_theme") or ""),
            "transferable_lesson": str(record.get("transferable_lesson") or ""),
            "query_intent": str(record.get("query_intent") or ""),
            "canonical_query": str(record.get("query") or ""),
            "doorway_title": doorway_title,
            "doorway_url": str(doorway_url) if doorway_url else "",
            "doorway_rationale": doorway_rationale,
            "expected_doorway": dict(doorway) if doorway and not no_handoff else None,
            "forbids_doorway": no_handoff,
            "doorway_omission_exception_reason": (
                doorway_omission_reason if no_handoff else ""
            ),
        }
    return standards


def resolve_exact_gold_standard(question: str) -> Optional[Dict[str, Any]]:
    """Resolve only an exact normalized question; never fuzzy-match a benchmark."""
    normalized = _normalize_question(question)
    if not normalized:
        return None
    return load_approved_standards().get(normalized)


# Default verbatim answer reuse is governed here, not by per-candidate opt-in.
# Thematic matching is deliberately conservative and deterministic: it requires
# multiple topic anchors, a compatible requested task, a strong unique winner,
# and returns the frozen response without provider paraphrase.
_VERBATIM_THEME_MIN_SCORE = 0.68
_VERBATIM_THEME_MIN_SHARED_ANCHORS = 2
_VERBATIM_THEME_WINNER_MARGIN = 0.08
_THEME_STOPWORDS = {
    "a", "an", "and", "are", "as", "at", "be", "been", "being", "but", "by",
    "can", "could", "did", "do", "does", "for", "from", "get", "give", "how",
    "i", "if", "in", "into", "is", "it", "me", "my", "of", "on", "or", "our",
    "person", "should", "that", "the", "their", "them", "there", "this", "to",
    "under", "use", "was", "we", "what", "when", "where", "which", "who", "why",
    "will", "with", "would", "you", "your",
}
_THEME_CONCEPTS = {
    "discernment": re.compile(
        r"\b(?:discernment|discern|judg(?:e)?ment|judgement|critical thinking|"
        r"signal and noise|signal from noise|filter question|what truly matters)\b", re.I
    ),
    "overload": re.compile(
        r"\b(?:overload(?:ed|ing)?|overwhelm(?:ed|ing)?|information saturation|"
        r"cognitive load|bombarded|too much information|competing demands|"
        r"crowded by thoughts|input overload)\b", re.I
    ),
    "attention_focus": re.compile(
        r"\b(?:attention|focus(?:ed|ing)?|single.task(?:ing)?|distraction|"
        r"interruptions?|input channels?)\b", re.I
    ),
    "prioritization": re.compile(
        r"\b(?:priorit(?:y|ies|ize|ise|ization|isation)|impact and urgency|"
        r"filter(?:ing)?|low.value|delegate|decision filter)\b", re.I
    ),
    "self_reflection": re.compile(
        r"\b(?:reflective review|self.review|meta.awareness|observe without judgment|"
        r"curiosity not judgment|daily review)\b", re.I
    ),
}


def _topic_anchors(text: Any) -> set[str]:
    value = str(text or "").casefold()
    anchors = {name for name, pattern in _THEME_CONCEPTS.items() if pattern.search(value)}
    words = re.findall(r"[a-z0-9]+", value)
    for word in words:
        if word in _THEME_STOPWORDS or len(word) < 4:
            continue
        # Small deterministic morphology normalization supports paraphrases
        # such as "overwhelmed/overwhelming" without fuzzy string guessing.
        normalized = word
        for suffix in ("ingly", "edly", "ation", "ments", "ment", "ing", "ed", "ies", "s"):
            if normalized.endswith(suffix) and len(normalized) - len(suffix) >= 4:
                normalized = normalized[:-len(suffix)] + ("y" if suffix == "ies" else "")
                break
        anchors.add(normalized)
    return anchors


def _question_intent(text: Any) -> str:
    query = str(text or "").casefold()
    if re.search(r"\b(?:difference between|compare|comparison|versus|vs\.?|distinguish)\b", query):
        return "comparison"
    if re.search(r"\b(?:why|cause|causes|what leads to|what makes)\b", query):
        return "causal_explanation"
    if re.search(r"\b(?:what is|define|meaning of|what does .{1,40} mean)\b", query):
        return "definition"
    if re.search(r"\b(?:should i|should we|which should|choose|decide|decision)\b", query):
        return "decision"
    if re.search(r"\b(?:how can|how do|how should|how to|develop|build|cultivate|improve|manage|handle|cope|practice|strengthen)\b", query):
        return "practical_guidance"
    return "other"


def _thematic_match_score(question: str, record: Dict[str, Any]) -> Dict[str, Any]:
    incoming_intent = _question_intent(question)
    record_intent = str(record.get("query_intent") or "").strip() or _question_intent(
        record.get("canonical_query") or ""
    )
    if incoming_intent != record_intent and "other" not in {incoming_intent, record_intent}:
        return {"eligible": False, "reason": "requested_task_mismatch", "score": 0.0, "shared_anchors": []}
    incoming_concepts = {
        name for name, pattern in _THEME_CONCEPTS.items()
        if pattern.search(str(question or "").casefold())
    }
    record_text = " ".join((
        str(record.get("canonical_query") or ""),
        str(record.get("known_theme") or ""),
        str(record.get("reasoning_family") or ""),
        str(record.get("transferable_lesson") or ""),
    ))
    record_concepts = {
        name for name, pattern in _THEME_CONCEPTS.items()
        if pattern.search(record_text.casefold())
    }
    shared_concepts = incoming_concepts & record_concepts
    # Semantic concept aliases carry more weight than raw word overlap: a
    # visitor may say "judgment" while the approved query says "discernment",
    # or "overwhelmed by information" while the record says "cognitive load".
    if len(shared_concepts) >= _VERBATIM_THEME_MIN_SHARED_ANCHORS:
        incoming_coverage = len(shared_concepts) / max(1, len(incoming_concepts))
        record_coverage = len(shared_concepts) / max(1, len(record_concepts))
        score = (0.72 * incoming_coverage) + (0.28 * record_coverage)
        shared = shared_concepts
    else:
        # Lexical fallback is stricter and cannot promote a single shared
        # generic word into thematic authority.
        incoming = _topic_anchors(question)
        record_profile = _topic_anchors(record_text)
        shared = incoming & record_profile
        incoming_coverage = len(shared) / max(1, len(incoming))
        record_coverage = len(shared) / max(1, len(record_profile))
        score = (0.72 * incoming_coverage) + (0.28 * record_coverage)
        if len(shared) < 3 or incoming_coverage < 0.60:
            return {"eligible": False, "reason": "insufficient_topic_anchors", "score": round(score, 4), "shared_anchors": sorted(shared)}
    return {
        "eligible": score >= _VERBATIM_THEME_MIN_SCORE,
        "reason": "strong_thematic_match" if score >= _VERBATIM_THEME_MIN_SCORE else "below_similarity_threshold",
        "score": round(score, 4),
        "shared_anchors": sorted(shared),
        "incoming_intent": incoming_intent,
        "record_intent": record_intent,
    }


def load_approved_gold_star_assets() -> list[Dict[str, Any]]:
    """Load all approved canonical Gold Stars as frozen verbatim answer assets.

    This separate list intentionally does not collapse records by normalized
    query: multiple reviewed versions can exist. Exact lookup prefers the
    governed exact resolver; unresolved conflicting Gold Star versions fail
    closed rather than arbitrarily selecting one. Thematic ranking likewise
    requires a clear unique winner.
    """
    payload = json.loads(_CANONICAL_GOLD_STAR_REGISTRY_PATH.read_text(encoding="utf-8"))
    records = payload.get("records")
    if not isinstance(records, list):
        raise ValueError("Canonical Gold Star registry records must be a list.")
    by_id = {
        str(record.get("benchmark_id") or ""): record
        for record in records if isinstance(record, dict)
    }
    assets = []
    for record in records:
        if not isinstance(record, dict):
            continue
        if record.get("status") != "USER_APPROVED_GOLD_STANDARD":
            continue
        query = str(record.get("query") or "").strip()
        answer = str(record.get("expected_response") or "").strip()
        if not query or not answer:
            continue
        successor_id = str(record.get("runtime_exact_query_successor") or "").strip()
        if successor_id:
            successor = by_id.get(successor_id)
            if (
                isinstance(successor, dict)
                and successor.get("replaces_exact_query_runtime_authority_of") == record.get("benchmark_id")
                and _normalize_question(successor.get("query")) == _normalize_question(query)
                and successor.get("status") == "USER_APPROVED_GOLD_STANDARD"
                and str(successor.get("expected_response") or "").strip()
            ):
                continue
            raise ValueError("Gold Star verbatim asset successor linkage is invalid: " + str(record.get("benchmark_id") or ""))
        doorway = record.get("expected_doorway") or {}
        verified_doorway = (
            str(record.get("doorway_status") or "").strip() == "VERIFIED_CANONICAL_DESTINATION"
            and isinstance(doorway, dict)
            and str(doorway.get("title") or "").strip()
            and re.fullmatch(r"https://geralddaquila\.com/[^\s]+", str(doorway.get("url") or ""), re.I)
        )
        capabilities = record.get("gold_star_capabilities") or {}
        assets.append({
            "benchmark_id": str(record.get("benchmark_id") or ""),
            "status": str(record.get("status") or ""),
            "canonical_query": query,
            "expected_response": answer,
            "reasoning_family": str(record.get("reasoning_family") or capabilities.get("reasoning_family") or ""),
            "known_theme": str(record.get("known_theme") or ""),
            "transferable_lesson": str(record.get("transferable_lesson") or ""),
            "query_intent": str(record.get("query_intent") or ""),
            "doorway_title": str(doorway.get("title") or "") if verified_doorway else "",
            "doorway_url": str(doorway.get("url") or "") if verified_doorway else "",
            "expected_doorway": dict(doorway) if verified_doorway else None,
            "forbids_doorway": not bool(verified_doorway),
            "verbatim_asset_authority": "USER_APPROVED_GOLD_STAR_DEFAULT",
            "gold_star_capabilities": dict(capabilities),
        })
    return assets


def resolve_verbatim_gold_standard(question: str) -> Optional[Dict[str, Any]]:
    """Serve an approved Gold Star verbatim for exact or strong thematic matches.

    Exact normalized questions always win. Thematic reuse is automatic for all
    user-approved Gold Stars but intentionally fails closed on weak, ambiguous,
    or materially different task matches. The returned expected_response is the
    frozen canonical text; callers must not paraphrase it.
    """
    normalized = _normalize_question(question)
    if not normalized:
        return None
    standards = load_approved_standards()
    exact = standards.get(normalized)
    if exact is not None:
        return {**exact, "match_type": "exact", "match_score": 1.0}
    assets = load_approved_gold_star_assets()
    exact_assets = [record for record in assets if _normalize_question(record.get("canonical_query")) == normalized]
    if exact_assets:
        answer_versions = {str(record.get("expected_response") or "") for record in exact_assets}
        if len(answer_versions) == 1:
            selected = exact_assets[0]
            return {**selected, "match_type": "exact", "match_score": 1.0}
        # If the exact query has multiple Gold Star answer versions, do not
        # guess. A governed exact resolver above may already have selected the
        # approved successor; otherwise this remains a genuine ambiguity.
        return None
    ranked = []
    # Canonical Gold Star assets precede legacy approved standards so the
    # canonical metadata/theme wins when a benchmark ID appears in both.
    candidates = assets + list(standards.values())
    seen_ids = set()
    for record in candidates:
        standard_question = _normalize_question(record.get("canonical_query") or record.get("query"))
        benchmark_id = str(record.get("benchmark_id") or "")
        if standard_question == normalized or record.get("status") != "USER_APPROVED_GOLD_STANDARD":
            continue
        if benchmark_id and benchmark_id in seen_ids:
            continue
        if benchmark_id:
            seen_ids.add(benchmark_id)
        match = _thematic_match_score(question, record)
        if match.get("eligible"):
            ranked.append((float(match["score"]), standard_question, record, match))
    ranked.sort(key=lambda item: item[0], reverse=True)
    if not ranked:
        return None
    if len(ranked) > 1 and ranked[0][0] - ranked[1][0] < _VERBATIM_THEME_WINNER_MARGIN:
        return None
    score, standard_question, record, match = ranked[0]
    return {
        **record,
        "match_type": "thematic_similarity",
        "match_score": score,
        "matched_topic_anchors": match["shared_anchors"],
        "canonical_question": record.get("canonical_query") or standard_question,
    }


def find_cross_question_standard_response(question: str, response: str) -> Optional[Dict[str, Any]]:
    """Find an approved answer reused for a different question.

    This is a final-boundary integrity check, not a fuzzy answer matcher. It
    only flags exact approved answer text and only when the incoming question
    is not that record's exact normalized question.
    """
    normalized_question = _normalize_question(question)
    normalized_response = str(response or "").strip()
    if not normalized_question or not normalized_response:
        return None
    for standard_question, record in load_approved_standards().items():
        # Frozen reference-only answers are reusable as deliberate exact-query
        # fixtures, but are not all formally approved as universal cross-query
        # sentinels. Only explicitly user-approved Gold Standards participate
        # in this leakage detector.
        if record.get("status") != "USER_APPROVED_GOLD_STANDARD":
            continue
        if standard_question == normalized_question:
            continue
        if record["expected_response"].strip() == normalized_response:
            return {**record, "standard_question": standard_question}
    return None
