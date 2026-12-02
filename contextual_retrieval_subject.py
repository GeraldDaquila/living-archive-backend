"""Bounded retrieval context for explicit referential Guide follow-ups.

Prior visitor questions and prior doorway titles are search hints only. They
never become evidence or recommendation authority; canonical retrieval and
the existing evidence and doorway gates remain responsible for validation.
"""
import re


_FOLLOWUP_PATTERNS = (
    r"\\b(?:that|this|those|these|same|previous|earlier|above)\\s+(?:source|passage|page|resource|claim|point|argument|topic|discussion|doorway)\\b",
    r"\\b(?:the|your|our)\\s+(?:previous|earlier|last|suggested)\\s+(?:source|passage|page|resource|claim|point|answer|doorway)\\b",
    r"\\b(?:cited|mentioned|linked|suggested)\\s+(?:archive\\s+)?(?:source|passage|page|resource)\\b",
    r"\\b(?:follow[ -]?up|continue(?:\\s+from)?|carry\\s+on)\\b",
    r"\\b(?:elaborate|expand|go\\s+deeper|explain\\s+more)\\b",
    r"\\bhow\\s+(?:does|did|do|is|was)\\s+(?:that|this|it|the\\s+source)\\b",
)


def _turn_content(item):
    if not isinstance(item, dict):
        return ""
    for key in ("question", "content", "message", "text", "response"):
        value = str(item.get(key) or "").strip()
        if value:
            return value
    return ""


def _role(item):
    if not isinstance(item, dict):
        return ""
    return str(item.get("role") or item.get("speaker") or "").strip().casefold()


def _doorway_title(item):
    if not isinstance(item, dict):
        return ""
    for key in ("doorway_title", "recommendation_title"):
        value = str(item.get(key) or "").strip()
        if value:
            return value[:180]
    for key in ("recommendation", "canonical_doorway", "doorway"):
        value = item.get(key)
        if isinstance(value, dict):
            title = str(value.get("title") or "").strip()
            if title:
                return title[:180]
    return ""


def _prior_search_hints(history):
    visitor_question = ""
    doorway_title = ""
    if isinstance(history, (list, tuple)):
        for item in list(history)[-8:]:
            role = _role(item)
            content = _turn_content(item)
            if role in {"user", "visitor", "human"}:
                visitor_question = content[:500]
            elif role in {"assistant", "guide", "bot"}:
                title = _doorway_title(item)
                if title:
                    doorway_title = title
        return visitor_question, doorway_title

    text = str(history or "").strip()
    if not text:
        return "", ""
    for line in text.splitlines()[-24:]:
        match = re.match(r"\\s*(visitor|user|human)\\s*(?:question)?\\s*:\\s*(.+)", line, re.I)
        if match:
            visitor_question = match.group(2).strip()[:500]
        title_match = re.match(
            r"\\s*(?:doorway_title|recommendation_title|continue exploring)\\s*:\\s*(.+)",
            line,
            re.I,
        )
        if title_match:
            doorway_title = title_match.group(1).strip()[:180]
    return visitor_question, doorway_title


def build_contextual_retrieval_query(question, history):
    """Return a search-only query for explicit follow-ups, or empty if unsafe."""
    current = str(question or "").strip()
    history_text = (
        "\\n".join(str(item) for item in history[-8:])
        if isinstance(history, (list, tuple))
        else str(history or "")
    )
    if not current or not history_text.strip():
        return ""
    if not any(re.search(pattern, current, re.I) for pattern in _FOLLOWUP_PATTERNS):
        return ""
    visitor_question, doorway_title = _prior_search_hints(history)
    hints = [value for value in (visitor_question, doorway_title) if value]
    if not hints:
        return ""
    # The current question remains first and primary. The previous visitor
    # question and doorway title only improve recall; they are not evidence.
    context = " | ".join(hints)
    return f"{current[:500]} | prior visitor topic (search hint only): {context}"[:1200]
