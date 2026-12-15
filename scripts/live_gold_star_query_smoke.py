"""Read-only live visitor-query acceptance smoke for approved exact cases and relevance controls."""
from __future__ import annotations

import json
import os
import re
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

# Running a script by path sets sys.path[0] to scripts/, not the repository root.
# Add the root explicitly so repository-level response contracts import reliably.
REPOSITORY_ROOT = Path(__file__).resolve().parents[1]
if str(REPOSITORY_ROOT) not in sys.path:
    sys.path.insert(0, str(REPOSITORY_ROOT))

SERVICES = {
    "primary": os.environ["PRIMARY_URL"].rstrip("/"),
    "mirror": os.environ["MIRROR_URL"].rstrip("/"),
}
REGISTRY = json.loads(Path("docs/qa/gold_standard_registry.json").read_text(encoding="utf-8"))
SOCIAL_REGISTRY = json.loads(Path("docs/qa/gold_star_registry.json").read_text(encoding="utf-8"))
EXACT_QUERY = "When can decentralization improve stewardship, and when can it weaken accountability?"
PHILIPPINES_FIXTURE = json.loads(
    Path("tests/fixtures/general-guide-philippines-parenting-risk-hope-family-choice-gold-star-2026-12-08.json").read_text(encoding="utf-8")
)
PHILIPPINES_QUERY = PHILIPPINES_FIXTURE["query"]
PHILIPPINES_PARAPHRASE_QUERY = "Why would anyone choose to raise children in the Philippines when there are many societal problems (poverty, low-trust, high-power distance), as well as natural disasters (typhoons, earthquakes, volcanic eruptions)?"
PHILIPPINES_EXPECTED = PHILIPPINES_FIXTURE["expected_response"]
PHILIPPINES_EXPECTED_DOORWAY = PHILIPPINES_FIXTURE["expected_doorway"]
RELATED_QUERY = "What safeguards help local decision-making remain accountable when authority is decentralized?"
UNRELATED_QUERY = "What is a practical way to prune tomato plants for healthy growth?"
OVERLOAD_QUERY = "How can a person develop discernment under conditions of overload?"
SOCIAL_JUDGMENT_QUERY = "How do fear, identity, belonging, and status influence judgment?"
SOUL_DIRECTION_V3_QUERY = "Where am I confusing urgency, fear, ambition, or spiritual excitement with genuine soul direction?"
SOUL_DIRECTION_V3_BENCHMARK_ID = "general-guide-urgency-fear-ambition-soul-direction-response-v3-2026-12-13"
INTEGRATION_QUERY = "What does integration mean across cognitive, emotional, ethical, and spiritual dimensions?"
AUTONOMY_INTERDEPENDENCE_QUERY = "What is the relationship between autonomy, dependence, and mature interdependence?"
from autonomy_dependence_interdependence_contract import autonomy_dependence_interdependence_recovery_response
from discernment_under_overload_contract import evaluate_discernment_under_overload_response
from social_judgment_mechanism_contract import evaluate_social_judgment_mechanism_response, social_judgment_recovery_response
from four_dimension_integration_contract import evaluate_four_dimension_integration_response
RECORD = next(
    item for item in REGISTRY["exact_query_release_candidates"]
    if item.get("query") == EXACT_QUERY
)
EXPECTED_EXACT = RECORD["expected_response"]

TRANSIENT_HTTP_STATUSES = {429, 502, 503, 504}
MAX_ATTEMPTS = 5
REQUEST_TIMEOUT_SECONDS = 110
BACKOFF_BASE_SECONDS = 5
BACKOFF_CAP_SECONDS = 30


def retry_delay(attempt: int) -> int:
    """Bounded exponential delay after a transient failure (attempt is 1-based)."""
    return min(BACKOFF_BASE_SECONDS * (2 ** (attempt - 1)), BACKOFF_CAP_SECONDS)


def post_query(base_url: str, query: str) -> dict:
    body = json.dumps({"query": query, "history": []}).encode("utf-8")
    request = urllib.request.Request(
        base_url + "/api/query",
        data=body,
        headers={"Content-Type": "application/json", "Accept": "application/json"},
        method="POST",
    )
    last_error: Exception | None = None
    for attempt in range(1, MAX_ATTEMPTS + 1):
        try:
            with urllib.request.urlopen(request, timeout=REQUEST_TIMEOUT_SECONDS) as response:
                if response.status != 200:
                    raise AssertionError(f"visitor query returned HTTP {response.status}")
                payload = json.loads(response.read().decode("utf-8"))
            break
        except urllib.error.HTTPError as exc:
            last_error = exc
            if exc.code not in TRANSIENT_HTTP_STATUSES or attempt == MAX_ATTEMPTS:
                raise RuntimeError(
                    f"visitor query gateway error after {attempt} attempt(s): HTTP {exc.code}"
                ) from exc
            delay = retry_delay(attempt)
            print(
                f"{base_url} transient visitor-query HTTP {exc.code}; "
                f"retry {attempt + 1}/{MAX_ATTEMPTS} after {delay}s"
            )
            time.sleep(delay)
        except (urllib.error.URLError, TimeoutError) as exc:
            last_error = exc
            if attempt == MAX_ATTEMPTS:
                raise RuntimeError(
                    f"visitor query transport failure after {attempt} attempt(s): {type(exc).__name__}"
                ) from exc
            delay = retry_delay(attempt)
            print(
                f"{base_url} transient visitor-query transport error ({type(exc).__name__}); "
                f"retry {attempt + 1}/{MAX_ATTEMPTS} after {delay}s"
            )
            time.sleep(delay)
    else:
        raise RuntimeError(f"visitor query failed after retries: {type(last_error).__name__}")

    answer = str(payload.get("response") or "").strip()
    if payload.get("ok") is not True or not answer:
        raise AssertionError(
            f"visitor query failed response contract: ok={payload.get('ok')}, length={len(answer)}"
        )
    return payload


def words(text: str) -> set[str]:
    return set(re.findall(r"[a-z0-9]+", text.casefold()))


def validate_case(service: str, kind: str, payload: dict) -> str:
    answer = str(payload["response"]).strip()
    answer_words = words(answer)
    if kind in {"philippines", "philippines_paraphrase"}:
        expected_doorway = PHILIPPINES_EXPECTED_DOORWAY
        expected_title = str(expected_doorway.get("title") or "").strip()
        expected_url = str(expected_doorway.get("url") or "").strip()
        actual_title = str(payload.get("doorway_title") or "").strip()
        actual_url = str(payload.get("doorway_url") or "").strip()
        if not expected_title or not expected_url:
            raise AssertionError("Philippines fixture is missing its approved doorway title or URL")
        if actual_title != expected_title or actual_url != expected_url:
            raise AssertionError(
                f"{service} Philippines {kind} doorway drift: "
                f"title={actual_title!r}, url={actual_url!r}; "
                f"expected title={expected_title!r}, url={expected_url!r}"
            )
        print(
            f"{service} Philippines {kind} approved doorway equality PASS; "
            f"title={actual_title!r}; url={actual_url}"
        )
    if kind in {"philippines", "philippines_paraphrase"}:
        if answer != PHILIPPINES_EXPECTED:
            raise AssertionError(
                f"{service} Philippines Gold Star answer drift: "
                f"got {len(answer)} chars; expected {len(PHILIPPINES_EXPECTED)} chars"
            )
        print(f"{service} Philippines {kind} exact fixture equality PASS")
    elif kind == "exact":
        if answer != EXPECTED_EXACT:
            raise AssertionError(
                f"{service} exact approved answer drift: got {len(answer)} chars; "
                f"expected {len(EXPECTED_EXACT)} chars; provider={payload.get('provider')}"
            )
        print(
            f"{service} exact registry equality PASS; provider={payload.get('provider')}; "
            f"processing={payload.get('processing')}; route_source={payload.get('route_source')}"
        )
    elif kind == "social_judgment":
        # Exact Gold Star authority belongs to the approved registry record.
        # The provider-independent recovery helper is a separate response contract
        # and must not be substituted for the registered immutable answer.
        social_record = next(
            item for item in SOCIAL_REGISTRY["records"]
            if item.get("query") == SOCIAL_JUDGMENT_QUERY
            and item.get("gold_star_capabilities", {}).get("exact_answer_authority") is True
        )
        expected_social_judgment = social_record["expected_response"]
        if answer != expected_social_judgment:
            raise AssertionError(
                f"{service} social-judgment approved registry answer drift: got {len(answer)} chars; "
                f"expected {len(expected_social_judgment)} chars; provider={payload.get('provider')}, "
                f"processing={payload.get('processing')}, route_source={payload.get('route_source')}"
            )
        print(f"{service} social-judgment approved registry equality PASS; chars={len(answer)}")
        report = evaluate_social_judgment_mechanism_response(answer)
        if report.get("status") == "fail":
            raise AssertionError(
                f"{service} social-judgment mechanism floor failed: "
                f"checks={report.get('failed_checks')}, chars={len(answer)}, "
                f"provider={payload.get('provider')}, processing={payload.get('processing')}, "
                f"route_source={payload.get('route_source')}"
            )
        if report.get("semantic_certification") is not False:
            raise AssertionError("social-judgment contract falsely claims semantic certification")
        print(f"{service} social-judgment mechanism floor PASS; status={report.get('status')}; chars={len(answer)}")
    elif kind == "soul_direction_v3":
        approved_record = next(
            item for item in SOCIAL_REGISTRY["records"]
            if item.get("benchmark_id") == SOUL_DIRECTION_V3_BENCHMARK_ID
        )
        expected_v3 = approved_record["expected_response"]
        if approved_record.get("status") != "USER_APPROVED_GOLD_STANDARD":
            raise AssertionError("soul-direction v3 registry record is not owner-approved")
        if answer != expected_v3:
            raise AssertionError(
                f"{service} owner-approved soul-direction v3 answer drift: "
                f"got {len(answer)} chars; expected {len(expected_v3)} chars; "
                f"provider={payload.get('provider')}, processing={payload.get('processing')}, "
                f"route_source={payload.get('route_source')}")
        if "\\\\n\\\\n" in answer or "\\\\n" in answer or "\\\\r" in answer:
            raise AssertionError(f"{service} soul-direction v3 contains literal escaped paragraph breaks")
        if "\n\n" not in expected_v3 and "\n" not in expected_v3:
            raise AssertionError("canonical soul-direction v3 registry answer lacks paragraph separators")
        print(f"{service} owner-approved soul-direction v3 registry equality PASS; chars={len(answer)}")
    elif kind == "autonomy_interdependence":
        expected_recovery = autonomy_dependence_interdependence_recovery_response()
        if answer != expected_recovery:
            raise AssertionError(
                f"{service} autonomy/interdependence recovery drift: got {len(answer)} chars; "
                f"expected {len(expected_recovery)} chars; provider={payload.get('provider')}, "
                f"processing={payload.get('processing')}, route_source={payload.get('route_source')}"
            )
        recovery = payload.get("visitor_transport_recovery") or {}
        if recovery.get("status") != "recovered" or recovery.get("recovery_kind") != "autonomy_dependence_interdependence_answer":
            raise AssertionError(f"{service} autonomy/interdependence response lacks expected recovery receipt: {recovery}")
        if payload.get("gold_star_v2_quality_floor", {}).get("status") != "pass":
            raise AssertionError(f"{service} autonomy/interdependence final response floor did not PASS")
        print(f"{service} autonomy/interdependence bounded recovery and final floor PASS; chars={len(answer)}")
    elif kind == "integration":
        report = evaluate_four_dimension_integration_response(answer)
        if report.get("status") == "fail":
            raise AssertionError(
                f"{service} four-dimension integration task-fit floor failed: "
                f"checks={report.get('failed_checks')}, chars={len(answer)}, "
                f"provider={payload.get('provider')}, processing={payload.get('processing')}, "
                f"route_source={payload.get('route_source')}"
            )
        if report.get("semantic_certification") is not False:
            raise AssertionError("integration contract falsely claims semantic certification")
        if payload.get("gold_star_v2_quality_floor", {}).get("status") != "pass":
            raise AssertionError("integration visitor response lacks final response-floor PASS")
        print(f"{service} four-dimension integration task-fit floor PASS; status={report.get('status')}; chars={len(answer)}")
    elif kind == "overload":
        report = evaluate_discernment_under_overload_response(OVERLOAD_QUERY, answer)
        if report.get("status") != "pass":
            raise AssertionError(
                f"{service} overload-discernment response failed task-fit contract: "
                f"status={report.get('status')}, failures={report.get('hard_failures')}, "
                f"chars={len(answer)}, provider={payload.get('provider')}, "
                f"processing={payload.get('processing')}, route_source={payload.get('route_source')}"
            )
        print(f"{service} overload-discernment task-fit contract PASS; chars={len(answer)}")
    elif kind == "related":
        if answer == EXPECTED_EXACT or EXPECTED_EXACT[:180] in answer:
            raise AssertionError(f"{service} related query received copied exact-answer text")
        subject = {
            "community", "local", "decentralization", "decentralized",
            "accountability", "responsibility", "oversight",
        }
        if len(answer) < 180 or len(answer_words & subject) < 2:
            raise AssertionError(
                f"{service} related response insufficient: chars={len(answer)}, "
                f"subject_hits={sorted(answer_words & subject)}, preview={answer[:350]!r}, "
                f"provider={payload.get('provider')}, processing={payload.get('processing')}, "
                f"route_source={payload.get('route_source')}"
            )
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


def main() -> None:
    live_answers = {kind: {} for kind in ("exact", "philippines", "philippines_paraphrase", "related", "unrelated", "overload", "social_judgment", "integration", "soul_direction_v3", "autonomy_interdependence")}
    live_doorways = {kind: {} for kind in ("philippines", "philippines_paraphrase")}
    
    for service, base_url in SERVICES.items():
        for kind, query in (
            ("exact", EXACT_QUERY),
            ("philippines", PHILIPPINES_QUERY),
            ("philippines_paraphrase", PHILIPPINES_PARAPHRASE_QUERY),
            ("related", RELATED_QUERY),
            ("unrelated", UNRELATED_QUERY),
            ("overload", OVERLOAD_QUERY),
            ("social_judgment", SOCIAL_JUDGMENT_QUERY),
            ("integration", INTEGRATION_QUERY),
            ("soul_direction_v3", SOUL_DIRECTION_V3_QUERY),
            ("autonomy_interdependence", AUTONOMY_INTERDEPENDENCE_QUERY),
        ):
            payload = post_query(base_url, query)
            live_answers[kind][service] = validate_case(service, kind, payload)
            if kind in live_doorways:
                live_doorways[kind][service] = (
                    str(payload.get("doorway_title") or "").strip(),
                    str(payload.get("doorway_url") or "").strip(),
                )
    
    # Approved doorway identity is also a visitor-facing Gold Star invariant.
    for kind in ("philippines", "philippines_paraphrase"):
        if live_doorways[kind]["primary"] != live_doorways[kind]["mirror"]:
            raise AssertionError(f"primary/mirror {kind} doorway parity FAIL")
        print(
            f"primary/mirror {kind} approved doorway parity PASS; "
            f"title={live_doorways[kind]['primary'][0]!r}"
        )
    
    # Immutable approved answers require byte-for-byte primary/mirror parity.
    for kind in ("exact", "philippines", "philippines_paraphrase", "overload", "soul_direction_v3", "autonomy_interdependence"):
        if live_answers[kind]["primary"] != live_answers[kind]["mirror"]:
            raise AssertionError(f"primary/mirror {kind} approved-answer parity FAIL")
        print(
            f"primary/mirror {kind} approved-answer parity PASS; "
            f"chars={len(live_answers[kind]['primary'])}"
        )
    
    print(
        "Live Gold Star visitor-query E2E PASS: exact approved answers including owner-approved soul-direction v3, registered paraphrase, "
        "related relevance, unrelated separation, overload-discernment, four-dimension integration task-fit, and autonomy/interdependence bounded recovery, approved Philippines doorway delivery, "
        "and exact primary/mirror answer and doorway parity."
    )
    


if __name__ == "__main__":
    main()
