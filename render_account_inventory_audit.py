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
PAGE_LIMIT = 100
EXPECTED = {
    "living-archive-backend": False,  # canonical primary must be active
    "living-archive-pr2814-quality-floor-candidate": True,
    "living-archive-safety-primary-candidate": True,
    "living-archive-pr2813-review": True,
}


def fetch_services(api_key: str, opener=urllib.request.urlopen) -> list[dict]:
    """Fetch every page. Render v1 pagination uses a cursor from the Link header."""
    services = []
    cursor = None
    seen_cursors = set()
    while True:
        params = {"limit": PAGE_LIMIT}
        if cursor:
            params["cursor"] = cursor
        url = API + "?" + urllib.parse.urlencode(params)
        request = urllib.request.Request(
            url,
            headers={"Authorization": f"Bearer {api_key}", "Accept": "application/json"},
        )
        with opener(request, timeout=30) as response:
            payload = json.loads(response.read().decode("utf-8"))
            link_header = response.headers.get("Link", "")
        if not isinstance(payload, list):
            raise RuntimeError("Render API returned unexpected services payload")
        if any(not isinstance(item, dict) for item in payload):
            raise RuntimeError("Render API returned a malformed service record")
        services.extend(payload)
        next_cursor = _next_cursor(link_header)
        if next_cursor is None:
            return services
        if next_cursor in seen_cursors:
            raise RuntimeError("Render API pagination cursor repeated")
        seen_cursors.add(next_cursor)
        cursor = next_cursor


def _next_cursor(link_header: str) -> str | None:
    """Extract the cursor from a Link header's rel=next URL."""
    for part in link_header.split(","):
        section = part.strip()
        if 'rel="next"' not in section and "rel=next" not in section:
            continue
        left = section.find("<")
        right = section.find(">", left + 1)
        if left < 0 or right < 0:
            raise RuntimeError("Render API returned malformed pagination Link header")
        query = urllib.parse.urlparse(section[left + 1:right]).query
        cursor_values = urllib.parse.parse_qs(query).get("cursor")
        if not cursor_values or not cursor_values[0]:
            raise RuntimeError("Render API next Link omitted its cursor")
        return cursor_values[0]
    return None


def audit(services: list[dict]) -> list[str]:
    found = {}
    errors = []
    for item in services:
        if not isinstance(item, dict):
            errors.append("Malformed service record: expected an object")
            continue
        service = item.get("service", item)
        if not isinstance(service, dict):
            errors.append("Malformed service record: expected a service object")
            continue
        name = service.get("name", "")
        if not isinstance(name, str):
            errors.append("Malformed service record: service name is not a string")
            continue
        if name.startswith("living-archive-"):
            if name in found:
                errors.append(f"Duplicate service name in inventory: {name}")
            found[name] = service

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
        if type(actual) is not bool:
            errors.append(f"{name}: suspended field must be a Boolean; got {actual!r}")
        elif actual != expected_suspended:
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
            print("\n".join(f"- {failure}" for failure in failures))
            sys.exit(1)
        print("Render Gerald's Workspace inventory audit: PASS")
        print("Canonical primary is active; three candidate/review services remain suspended.")
        print("USE2-Mirror and Mini-USE services are separate workspaces and are not covered by this audit.")
    except (urllib.error.HTTPError, urllib.error.URLError, TimeoutError, RuntimeError, ValueError) as error:
        print(f"Render API inventory audit could not verify workspace state: {error}", file=sys.stderr)
        sys.exit(2)
