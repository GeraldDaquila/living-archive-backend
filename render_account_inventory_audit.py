"""Read-only Render inventory audit for Gerald's Workspace Living Archive services."""
import json
import os
import sys
import urllib.error
import urllib.parse
import urllib.request

API = "https://api.render.com/v1/services"
WORKSPACE_ID = "tea-da80ooqjnfac739kt5bg"
PAGE_SIZE = 100
EXPECTED = {
    "living-archive-backend": "not_suspended",
    "living-archive-pr2814-quality-floor-candidate": "suspended",
    "living-archive-safety-primary-candidate": "suspended",
    "living-archive-pr2813-review": "suspended",
}


def fetch_services(api_key: str, opener=urllib.request.urlopen) -> list[dict]:
    """Fetch only the intended workspace and fail if returned records escape it."""
    services = []
    cursor = None
    seen_cursors = set()
    while True:
        params = {"limit": PAGE_SIZE, "ownerId": WORKSPACE_ID}
        if cursor:
            params["cursor"] = cursor
        request = urllib.request.Request(
            f"{API}?{urllib.parse.urlencode(params)}",
            headers={"Authorization": f"Bearer {api_key}", "Accept": "application/json"},
        )
        with opener(request, timeout=30) as response:
            payload = json.loads(response.read().decode("utf-8"))
        if not isinstance(payload, list):
            raise RuntimeError("Render API returned unexpected services payload")
        for item in payload:
            service = item.get("service", item) if isinstance(item, dict) else None
            if not isinstance(service, dict):
                raise RuntimeError("Malformed service record; refusing to pass inventory audit")
            if service.get("ownerId") != WORKSPACE_ID:
                raise RuntimeError("Render API returned service outside configured workspace; refusing to pass")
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
    ids = set()
    errors = []
    for item in services:
        if not isinstance(item, dict):
            errors.append("Malformed service record; refusing to pass inventory audit.")
            continue
        service = item.get("service", item)
        if not isinstance(service, dict):
            return ["Malformed service record; refusing to pass inventory audit."]
        if service.get("ownerId") != WORKSPACE_ID:
            errors.append("Service record belongs to a different workspace; refusing to pass.")
            continue
        name = service.get("name", "")
        if not name.startswith("living-archive-"):
            continue
        service_id = service.get("id")
        if not service_id:
            errors.append(f"{name}: stable service ID missing; refusing to pass.")
        elif service_id in ids:
            errors.append(f"{name}: duplicate service ID {service_id!r}; refusing to pass.")
        ids.add(service_id)
        if name in found:
            errors.append(f"{name}: duplicate service name in target workspace; refusing to pass.")
            continue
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
        if actual not in ("suspended", "not_suspended"):
            errors.append(f"{name}: suspended field missing or invalid ({actual!r}); refusing to pass")
        elif actual != expected_suspended:
            errors.append(f"{name}: expected suspended={expected_suspended}, got {actual}")
    return errors


if __name__ == "__main__":
    key = os.environ.get("RENDER_API_KEY")
    if not key:
        print("RENDER_API_KEY secret is required; inventory audit cannot run.", file=sys.stderr)
        sys.exit(2)
    try:
        failures = audit(fetch_services(key))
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
