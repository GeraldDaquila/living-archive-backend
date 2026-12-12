"""Source-contract regression for Guide main-query reset ownership fencing.

This is a static contract check, not a browser/runtime race test. The delayed-response
browser acceptance remains required before release.
"""
from pathlib import Path
import re
import unittest

SOURCE = Path("wordpress/living-archive-guide-v489.247-response-integrity.js")


def function_body(source: str, name: str) -> str:
    marker = f"function {name}"
    position = source.find(marker)
    if position < 0:
        raise AssertionError(f"Missing function: {name}")
    opening = source.find("{", position)
    if opening < 0:
        raise AssertionError(f"Missing function body: {name}")
    depth = 1
    for index in range(opening + 1, len(source)):
        if source[index] == "{":
            depth += 1
        elif source[index] == "}":
            depth -= 1
            if depth == 0:
                return source[opening + 1:index]
    raise AssertionError(f"Unclosed function: {name}")
