""""Visitor-visible citations for verified T4 source-precedence evidence.

This renders source identity only. It does not certify that a source entails
any particular claim in the composed answer.
"""
from __future__ import annotations

import re
from typing import Any, Mapping
from urllib.parse import urlsplit


_ALLOWED_HOSTS = {"geralddaquila.com", "www.geralddaquila.com"}
_LEADING_EMOJI_DECORATION = re.compile(
    r"^[\s\U0001F000-\U0001FAFF\u2600-\u27BF\uFE0E\uFE0F\u200D\u20E3]+"
)


def _clean_source_title(value: Any) -> str:
    """Remove decorative leading emoji while preserving the canonical title."""
    title = " ".join(str(value or "").split())
    return _LEADING_EMOJI_DECORATION.sub("", title).strip()


def append_verified_source_citations(
    response: Any,
    answer_basis: Any,
    references: Any,
) -> str:
    """Append clean Markdown links only for verified Archive source records."""
    answer = str(response or "").strip()
    basis = answer_basis if isinstance(answer_basis, Mapping) else {}
    if str(basis.get("kind") or "").strip() != "archive_supported":
        return answer
    if not isinstance(references, (list, tuple)):
        return answer

    citations: list[tuple[str, str]] = []
    seen: set[str] = set()
    for reference in references:
        if not isinstance(reference, Mapping):
            continue
        if str(reference.get("source_type") or "") != "canonical_archive":
            continue
        title = _clean_source_title(reference.get("title"))
        url = str(reference.get("url") or "").strip()
        try:
            parsed = urlsplit(url)
            valid_url = (
                parsed.scheme.casefold() == "https"
                and (parsed.hostname or "").casefold() in _ALLOWED_HOSTS
                and parsed.username is None
                and parsed.password is None
                and parsed.port in (None, 443)
            )
        except Exception:
            valid_url = False
        if not title or not valid_url or url in seen:
            continue
        # The shared renderer can run at both composition and final delivery.
        # Do not duplicate a citation already present in the current answer.
        if f"]({url})" in answer:
            continue
        seen.add(url)
        # Titles are source metadata, not Markdown syntax.
        safe_title = title.replace("[", "(").replace("]", ")")
        citations.append((safe_title, url))

    if not citations:
        return answer
    block = "**Sources**\n" + "\n".join(
        f"- [{title}]({url})" for title, url in citations
    )
    return f"{answer}\n\n{block}" if answer else block
