"""Read-only Render API inventory audit for Living Archive services.

Requires RENDER_API_KEY in the environment. This audit intentionally scopes to
service names beginning living-archive-; other Render-hosted products (e.g.
Mini-USE Payhip) are separate visitor-facing applications and are not governed
by this repository's Living Archive runtime policy.
"""
import json
import os
import sys
import urllib.error
import urllib.request

API = "https://api.render.com/v1/services?limit=100"
EXPECTED = {
    "living-archive-backend": "not_suspended",  # canonical Gerald's Workspace primary
    "living-archive-backend-mirror": "not_suspended",  # free USE2 failover/test mirror
    "living-archive-safety-staging": "not_suspended",  # free safety validation staging
    "living-archive-pr2814-quality-floor-candidate": "suspended",
    "living-archive-safety-primary-candidate": "suspended",
    "living-archive-pr2813-review": "suspended",
}


def fetch_services(api_key: str) -> list[dict]:
    request = urllib.request.Request(
        API,
        headers={"Authorization": f"Bearer {api_key}", "Accept": "application/json"},
    )
    with urllib.request.urlopen(request, timeout=30) as response:
        payload = json.loads(response.read().decode("utf-8"))
    if not isinstance(payload, list):
        raise RuntimeError("Render API returned unexpected services payload")
    return payload


def audit(services: list[dict]) -> list[str]:
    found = {}
    for item in services:
        service = item.get("service", item)
        name = service.get("name", "")
        if name.startswith("living-archive-"):
            found[name] = service
    errors = []
    unexpected = sorted(set(found) - set(EXPECTED))
    missing = sorted(set(EXPECTED) - set(found))
    if unexpected:
        errors.append("Unapproved Living Archive Render service(s): " + ", ".join(unexpected))
    if missing:
        errors.append("Expected Living Archive service(s) missing from account inventory: " + ", ".join(missing))
    for name, expected_status in EXPECTED.items():
        if name not in found:
            continue
        actual = found[name].get("suspended", "unknown")
        if actual != expected_status:
            errors.append(f"{name}: expected suspended={expected_status}, got {actual}")
    return errors


if __name__ == "__main__":
    key = os.environ.get("RENDER_API_KEY")
    if not key:
        print("RENDER_API_KEY secret is required; inventory audit cannot run.", file=sys.stderr)
        sys.exit(2)
    try:
        services = fetch_services(key)
        failures = audit(services)
        if failures:
            print("Render Living Archive inventory audit: FAIL")
            print("\\n".join(f"- {failure}" for failure in failures))
            sys.exit(1)
        print("Render Living Archive inventory audit: PASS")
        print("Canonical primary, free mirror and free safety staging are present; candidate/review services remain suspended.")
        print("Other Render-hosted projects are out of this repository's Living Archive scope.")
    except (urllib.error.HTTPError, urllib.error.URLError, TimeoutError, RuntimeError, ValueError) as error:
        print(f"Render API inventory audit could not verify account state: {error}", file=sys.stderr)
        sys.exit(2)
