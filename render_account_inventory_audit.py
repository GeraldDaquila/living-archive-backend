"""Read-only Render inventory audit for Gerald's Workspace Living Archive services.

Requires RENDER_API_KEY stored as a GitHub Actions secret. Use a Render API key
with read-only access to Gerald's Workspace. This key-scoped audit is not an
account-wide cross-workspace inventory; USE2 mirror and Mini-USE safety staging
are deliberately outside this workspace audit.
"""
import json
import os
import sys
import urllib.error
import urllib.parse
import urllib.request

API = "https://api.render.com/v1/services"
PAGE_SIZE = 100
EXPECTED = {
    "living-archive-backend": "not_suspended",  # canonical primary must be active
    "living-archive-pr2814-quality-floor-candidate": "suspended",
    "living-archive-safety-primary-candidate": "suspended",
    "living-archive-pr2813-review": "suspended",
}


def fetch_services(api_key: str) -> list[dict]:
    services = []
    cursor = None
    seen_cursors = set()
    while True:
        params = {"limit": PAGE_SIZE}
        if cursor:
            params["cursor"] = cursor
        request = urllib.request.Request(
            f"{API}?{urllib.parse.urlencode(params)}",
            headers={"Authorization": f"Bearer {api_key}", "Accept": "application/json"},
        )
        with urllib.request.urlopen(request, timeout=30) as response:
            payload = json.loads(response.read().decode("utf-8"))
        if not isinstance(payload, list):
            raise RuntimeError("Render API returned unexpected services payload")
        services.extend(payload)
        next_cursor = payload[-1].get("cursor") if payload else None
        if not next_cursor:
            break
        if next_cursor in seen_cursors:
            raise RuntimeError("Render API repeated a pagination cursor")
        seen_cursors.add(next_cursor)
        cursor = next_cursor
    return services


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
        errors.append("Unapproved Gerald's Workspace Living Archive service(s): " + ", ".join(unexpected))
    if missing:
        errors.append("Expected Gerald's Workspace service(s) missing from inventory: " + ", ".join(missing))
    for name, expected_suspended in EXPECTED.items():
        if name not in found:
            continue
        actual = found[name].get("suspended")
        if actual != expected_suspended:
            errors.append(f"{name}: expected suspended={expected_suspended}, got {actual}")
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
            print("Render Gerald's Workspace inventory audit: FAIL")
            print("\\n".join(f"- {failure}" for failure in failures))
            sys.exit(1)
        print("Render Gerald's Workspace inventory audit: PASS")
        print("Canonical primary is active; three candidate/review services remain suspended.")
        print("USE2-Mirror and Mini-USE services are separate workspaces and are not covered by this audit.")
    except (urllib.error.HTTPError, urllib.error.URLError, TimeoutError, RuntimeError, ValueError) as error:
        print(f"Render API inventory audit could not verify workspace state: {error}", file=sys.stderr)
        sys.exit(2)
}