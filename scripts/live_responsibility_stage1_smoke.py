"""Live primary/mirror acceptance for the owner-authorized responsibility Stage 1 retest."""
from __future__ import annotations

import json
import os
import time
import urllib.error
import urllib.request
from pathlib import Path

PRIMARY_URL = os.environ["PRIMARY_URL"].rstrip("/")
MIRROR_URL = os.environ["MIRROR_URL"].rstrip("/")
EXPECTED_RUNTIME_SHA = os.environ["EXPECTED_RUNTIME_SHA"]
REGISTRY = json.loads(
    Path("docs/qa/gold_standard_registry.json").read_text(encoding="utf-8")
)
BENCHMARK_ID = "general-guide-responsibility-capacity-exact-query-release-2026-12-16"
CANDIDATE = next(
    item for item in REGISTRY["exact_query_release_candidates"]
    if item.get("benchmark_id") == BENCHMARK_ID
)
QUERY = CANDIDATE["query"]
EXPECTED_RESPONSE = CANDIDATE["expected_response"]


def get_json(url: str, timeout: int = 15) -> dict:
    request = urllib.request.Request(url, headers={"Accept": "application/json"})
    with urllib.request.urlopen(request, timeout=timeout) as response:
        if response.status != 200:
            raise AssertionError(f"GET {url} returned HTTP {response.status}")
        return json.loads(response.read().decode("utf-8"))


def wait_for_deployed_commit(service: str, base_url: str) -> dict:
    last = None
    for attempt in range(1, 61):
        try:
            audit = get_json(base_url + "/api/integration-audit")
            last = {
                "version": audit.get("version"),
                "fingerprint": audit.get("fingerprint"),
                "deployment_commit_sha": audit.get("deployment_commit_sha"),
                "source_sha256": audit.get("source_sha256"),
            }
            if (
                audit.get("deployment_commit_sha") == EXPECTED_RUNTIME_SHA
                and str(audit.get("fingerprint") or "").startswith("USE-")
                and audit.get("source_sha256")
            ):
                print(f"{service} deployed commit PASS: {last}")
                return audit
            print(f"{service} awaiting expected commit ({attempt}/60): {last}")
        except (urllib.error.URLError, TimeoutError, ValueError) as exc:
            last = f"{type(exc).__name__}: {str(exc)[:180]}"
            print(f"{service} audit read retry ({attempt}/60): {last}")
        time.sleep(10)
    raise RuntimeError(
        f"{service} did not expose expected deployment commit "
        f"{EXPECTED_RUNTIME_SHA}; last observation={last}"
    )


def post_exact_query(service: str, base_url: str) -> dict:
    body = json.dumps({"query": QUERY, "history": []}).encode("utf-8")
    request = urllib.request.Request(
        base_url + "/api/query",
        data=body,
        headers={"Content-Type": "application/json", "Accept": "application/json"},
        method="POST",
    )
    with urllib.request.urlopen(request, timeout=110) as response:
        if response.status != 200:
            raise AssertionError(f"{service} visitor query returned HTTP {response.status}")
        payload = json.loads(response.read().decode("utf-8"))

    answer = str(payload.get("response") or "").strip()
    if payload.get("ok") is not True:
        raise AssertionError(f"{service} exact responsibility query returned ok={payload.get('ok')}")
    if answer != EXPECTED_RESPONSE:
        raise AssertionError(
            f"{service} responsibility Stage 1 answer drift: "
            f"got {len(answer)} chars; expected {len(EXPECTED_RESPONSE)}; "
            f"processing={payload.get('processing')}; route_source={payload.get('route_source')}"
        )
    doorway_aliases = (
        "recommendation", "recommendations", "canonical_doorway", "authoritative_doorway",
        "canonical_recommendation", "archive_doorway", "recommendation_canonical_primary",
        "recommendation_canonical_secondary", "recommendation_canonical",
        "recommended_resource", "recommended_resources", "continue_exploring", "related_resource",
    )
    exposed = {
        key: payload.get(key)
        for key in doorway_aliases
        if key not in {"recommendation", "canonical_doorway", "authoritative_doorway"}
        and payload.get(key)
    }
    expected_title = "How Do I Become Someone Capable of Serving Others Well?"
    expected_url = "https://geralddaquila.com/how-do-i-become-someone-capable-of-serving-others-well/"
    recommendation = payload.get("recommendation")
    if (
        not isinstance(recommendation, dict)
        or recommendation.get("title") != expected_title
        or recommendation.get("url") != expected_url
        or payload.get("doorway_title") != expected_title
        or payload.get("doorway_url") != expected_url
        or payload.get("canonical_doorway") != recommendation
        or payload.get("authoritative_doorway") != recommendation
        or payload.get("doorway_decision") != "selected"
        or payload.get("doorway_selection_source") != "canonical_query_doorway_registry"
        or exposed
    ):
        raise AssertionError(
            f"{service} responsibility exact-query doorway mismatch: "
            f"recommendation={recommendation!r}; title={payload.get('doorway_title')!r}; "
            f"url={payload.get('doorway_url')!r}; aliases={list(exposed)}; "
            f"decision={payload.get('doorway_decision')!r}; "
            f"source={payload.get('doorway_selection_source')!r}"
        )
    if payload.get("route_source") != "guide_final_visitor_boundary":
        raise AssertionError(
            f"{service} responsibility answer did not pass through final visitor boundary: "
            f"{payload.get('route_source')}"
        )
    print(
        f"{service} responsibility Stage 1 exact-response PASS; chars={len(answer)}; "
        f"processing={payload.get('processing')}; route_source={payload.get('route_source')}; "
        f"doorway={payload.get('doorway_title')!r}"
    )
    return payload


def main() -> None:
    if CANDIDATE.get("status") != "OWNER_AUTHORIZED_STAGE_1_RETEST":
        raise AssertionError("responsibility candidate is not in owner-authorized Stage 1 state")
    capabilities = CANDIDATE.get("gold_star_capabilities") or {}
    if (
        capabilities.get("exact_answer_authority") is not True
        or capabilities.get("exact_question_only_serving") is not True
        or capabilities.get("active_quality_contributor") is not False
        or capabilities.get("deterministic_fallback_eligible") is not False
        or capabilities.get("doorway_authority") is not False
    ):
        raise AssertionError("responsibility Stage 1 authority boundary is invalid")

    services = {
        "primary": PRIMARY_URL,
        "mirror": MIRROR_URL,
    }
    for name, base_url in services.items():
        wait_for_deployed_commit(name, base_url)

    answers = {
        name: post_exact_query(name, base_url)
        for name, base_url in services.items()
    }
    if answers["primary"]["response"] != answers["mirror"]["response"]:
        raise AssertionError("primary/mirror responsibility Stage 1 response parity failed")
    print(
        "Responsibility Stage 1 live acceptance PASS: exact corrected response delivered "
        "on both production services with the separately registered exact-query doorway; "
        "the answer candidate retains no general doorway or Gold Star authority."
    )


if __name__ == "__main__":
    main()
