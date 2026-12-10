"""Shared exact-query normalization contract for registry validation and runtime resolution."""
import re

_TRANSLATION = str.maketrans({
    "‐": "-", "‑": "-", "‒": "-", "–": "-", "—": "-", "−": "-",
    "‘": "'", "’": "'", "ʼ": "'", "＇": "'",
})


def normalize_exact_query(value):
    """Normalize typography, whitespace, case, and terminal punctuation only.

    Matching remains exact after normalization: no token, semantic, or fuzzy
    query expansion is permitted by this contract.
    """
    text = str(value or "").translate(_TRANSLATION)
    normalized = re.sub(r"\\s+", " ", text).strip().casefold()
    return re.sub(r"[?.!]+$", "", normalized).strip()
