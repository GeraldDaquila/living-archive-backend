"""Fail-closed repository guard for Render runtime declarations.

This is a repository declaration guard, not an account-level Render inventory.
The canonical Gerald's Workspace production service is provisioned in Render and
is intentionally not declared here. The only retained Blueprint is the USE2
mirror; QA/candidate/review/staging Blueprints must not be persisted as runtimes.
"""
from pathlib import Path
import re
import sys

ROOT = Path(__file__).resolve().parent
ALLOWED_BLUEPRINTS = {"render.yaml"}
ALLOWED_SERVICE = "living-archive-backend-mirror"
FORBIDDEN_NAME = re.compile(r"(?:candidate|review|qa|staging)", re.IGNORECASE)


def validate_render_declarations(root: Path = ROOT) -> list[str]:
    errors: list[str] = []
    declarations = sorted(root.glob("render*.yaml")) + sorted(root.glob("render*.yml"))
    names = {p.name for p in declarations}
    unexpected = names - ALLOWED_BLUEPRINTS
    if unexpected:
        errors.append("Unexpected Render Blueprint(s): " + ", ".join(sorted(unexpected)))
    primary = root / "render.yaml"
    if not primary.exists():
        errors.append("Missing allowlisted USE2 mirror Blueprint: render.yaml")
        return errors
    content = primary.read_text(encoding="utf-8")
    service_names = re.findall(r"^\s{4}name:\s*([A-Za-z0-9._-]+)\s*$", content, re.MULTILINE)
    if service_names != [ALLOWED_SERVICE]:
        errors.append(f"render.yaml must declare exactly one service named {ALLOWED_SERVICE!r}; found {service_names!r}")
    if FORBIDDEN_NAME.search(content):
        errors.append("Render Blueprint contains candidate/review/QA/staging service naming")
    if re.search(r"^\s{4}branch:\s*main\s*$", content, re.MULTILINE):
        errors.append("Render Blueprint must not deploy main; production is managed by the canonical Gerald's Workspace service")
    if not re.search(r"^\s{4}plan:\s*free\s*$", content, re.MULTILINE):
        errors.append("Allowlisted USE2 mirror Blueprint must remain on the free plan")
    return errors


if __name__ == "__main__":
    failures = validate_render_declarations()
    if failures:
        print("Render runtime policy: FAIL")
        print("\n".join(f"- {failure}" for failure in failures))
        sys.exit(1)
    print("Render runtime policy: PASS (repository declarations only; live account inventory is separate)")
