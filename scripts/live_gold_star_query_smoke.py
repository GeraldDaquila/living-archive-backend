"""Read-only live visitor-query acceptance smoke for exact/related/unrelated Gold Star cases."""
from __future__ import annotations

import json
import os
import re
import urllib.request
import time
from pathlib import Path

SERVICES = {
    "primary": os.environ["PRIMARY_URL"].rstrip("/"),
    "mirror": os.environ["MIRROR_URL"].rstrip("/"),
}
REGISTRY = json.loads(Path("docs/qa/gold_standard_registry.json").read_text(encoding="utf-8"))
EXACT_QUERY = "When can decentralization improve stewardship, and when can it weaken accountability?"
PHILIPPINES_FIXTURE = json.loads(Path("tests/fixtures/general-guide-philippines-parenting-risk-hope-family-choice-gold-star-2026-12-08.json").read_text(encoding="utf-8"))
PHILIPPINES_QUERY = PHILIPPINES_FIXTURE["query"]
PHILIPPINES_EXPECTED = PHILIPPINES_FIXTURE["expected_response"]
RELATED_QUERY = "What safeguards help local decision-making remain accountable when authority is decentralized?"
UNRELATED_QUERY = "What is a practical way to prune tomato plants for healthy growth?"
RECORD = next(
    item for item in REGISTRY["exact_query_release_candidates"]
    if item.get("query") == EXACT_QUERY
)
EXPECTED_EXACT = RECORD["expected_response"]


def post_query(base_url: str, query: str) -> dict:
    body = json.dumps({"query": query, "history": []}).encode("utf-8")
    request = urllib.request.Request(
        base_url + "/api/query",
        data=body,
        headers={"Content-Type": "application/json", "Accept": "application/json"},
        method="POST",
    )
    last_error = None
    for attempt in range(1, 6):
        try:
            with urllib.request.urlopen(request, timeout=110) as response:
                if response.status != 200:
                    raise AssertionError(f"visitor query returned HTTP {response.status}")
                payload = json.loads(response.read().decode("utf-8"))
            break
        except urllib.error.HTTPError as exc:
            last_error = exc
            if exc.code not in {429, 502, 503, 504} or attempt == 5:
                raise RuntimeError(f"visitor query gateway error after {attempt} attempt(s): HTTP {exc.code}") from exc
            print(f"{base_url} transient visitor-query HTTP {exc.code}; retry {attempt}/5 with bounded exponential backoff")
            time.sleep(min(5 * (2 ** (attempt - 1)), 30))
        except (urllib.error.URLError, TimeoutError) as exc:
            last_error = exc
            if attempt == 5:
                raise RuntimeError(f"visitor query transport failure after {attempt} attempt(s): {type(exc).__name__}") from exc
            print(f"{base_url} transient visitor-query transport error; retry {attempt}/3 after 12s")
            time.sleep(12)
    else:
        raise RuntimeError(f"visitor query failed after retries: {type(last_error).__name__}")
    answer = str(payload.get("response") or "").strip()
    if payload.get("ok") is not True or not answer:
        raise AssertionError(f"visitor query failed response contract: ok={payload.get('ok')}, length={len(answer)}")
    return payload


def words(text: str) -> set[str]:
    return set(re.findall(r"[a-z0-9]+", text.casefold()))


def validate_case(service: str, kind: str, query: str, payload: dict) -> str:
    answer = str(payload["response"]).strip()
    answer_words = words(answer)
    if kind == "philippines":
        if answer != PHILIPPINES_EXPECTED:
            raise AssertionError(f"{service} Philippines Gold Star answer drift: got {len(answer)} chars; expected {len(PHILIPPINES_EXPECTED)} chars")
        print(f"{service} Philippines Gold Star fixture equality PASS")
    elif kind == "exact":
        if answer != EXPECTED_EXACT:
            raise AssertionError(
                f"{service} exact approved answer drift: got {len(answer)} chars; "
                f"expected {len(EXPECTED_EXACT)} chars; provider={payload.get('provider')}"
            )
        print(f"{service} exact registry equality PASS; provider={payload.get('provider')}; processing={payload.get('processing')}; route_source={payload.get('route_source')}")
    elif kind == "related":
        if answer == EXPECTED_EXACT or EXPECTED_EXACT[:180] in answer:
            raise AssertionError(f"{service} related query received copied exact-answer text")
        subject = {"community", "local", "decentralization", "decentralized", "accountability", "responsibility", "oversight"}
        if len(answer) < 180 or len(answer_words & subject) < 2:
            raise AssertionError(f"{service} related response insufficient: chars={len(answer)}, subject_hits={sorted(answer_words & subject)}, preview={answer[:350]!r}, provider={payload.get('provider')}, processing={payload.get('processing')}, route_source={payload.get('route_source')}")
    elif kind == "unrelated":
        if answer == EXPECTED_EXACT or EXPECTED_EXACT[:180] in answer:
            raise AssertionError(f"{service} unrelated query received copied Gold Star answer")
        subject = {"tomato", "tomatoes", "plant", "plants", "prune", "pruning", "garden", "gardening"}
        if len(answer) < 80 or not answer_words & subject:
            raise AssertionError(f"{service} unrelated query failed to stay on its own subject")
    print(
        f"{service} {kind}: PASS; chars={len(answer)}; "
        f"provider={payload.get('provider')}; processing={payload.get('processing')}; "
        f"route_source={payload.get('route_source')}"
    )
    return answer


live_answers = {kind: {} for kind in ("exact", "philippines", "related", "unrelated")}

for service, base_url in SERVICES.items():
    for kind, query in (
        ("exact", EXACT_QUERY),
        ("philippines", PHILIPPINES_QUERY),
        ("related", RELATED_QUERY),
        ("unrelated", UNRELATED_QUERY),
    ):
        payload = post_query(base_url, query)
        live_answers[kind][service] = validate_case(service, kind, query, payload)

# The canonical exact-query answer is immutable authority and must be identical
# across replicas. General-inquiry answers can vary in wording/length; validate
# each replica's relevance and separation instead of imposing textual identity.
if live_answers["exact"]["primary"] != live_answers["exact"]["mirror"]:
    raise AssertionError(
        "primary/mirror exact approved-answer parity FAIL: "
        f"primary_chars={len(live_answers['exact']['primary'])}, "
        f"mirror_chars={len(live_answers['exact']['mirror'])}"
    )
print(f"primary/mirror exact approved-answer parity PASS; chars={len(live_answers['exact']['primary'])}")
if live_answers["philippines"]["primary"] != live_answers["philippines"]["mirror"]:
    raise AssertionError("primary/mirror Philippines Gold Star parity FAIL")
print("primary/mirror Philippines Gold Star parity PASS")
print("Live Gold Star visitor-query E2E PASS: both exact approved answers, related relevance, unrelated separation, and replica parity.")
