"""Guard GitHub Actions path filters against multi-path literal mistakes."""

from pathlib import Path
import re


WORKFLOW = Path(".github/workflows/gold-standard-registry-validation.yml")


def _event_paths(workflow_text: str, event: str) -> list[str]:
    lines = workflow_text.splitlines()
    start = next(
        index for index, line in enumerate(lines)
        if line == f"  {event}:"
    )
    section = []
    for line in lines[start + 1:]:
        if re.match(r"^  [A-Za-z_][A-Za-z0-9_-]*:", line):
            break
        section.append(line)

    paths_start = next(
        index for index, line in enumerate(section)
        if line == "    paths:"
    )
    entries = []
    for line in section[paths_start + 1:]:
        if not line.startswith("      - "):
            break
        match = re.fullmatch(r'      - "([^"]+)"', line)
        assert match, f"Unexpected path-filter entry: {line!r}"
        entries.append(match.group(1))
    return entries


def test_registry_workflow_paths_are_single_unambiguous_paths():
    workflow_text = WORKFLOW.read_text(encoding="utf-8")

    for event in ("pull_request", "push"):
        paths = _event_paths(workflow_text, event)
        assert paths, f"{event} path filter must not be empty"
        assert all(not re.search(r"\s", path) for path in paths), (
            f"{event} contains a path entry with embedded whitespace; "
            "list each file/glob as its own YAML item"
        )


def test_archive_and_workflow_contract_tests_trigger_registry_validation():
    workflow_text = WORKFLOW.read_text(encoding="utf-8")
    required = {
        "tests/test_ecosystem_orientation_audit_baseline.py",
        "tests/test_archive_inquiry_certainty_gold_star.py",
        "tests/test_github_workflow_path_filters.py",
        "tests/test_spiritual_language_accountability_gold_star.py",
        "tests/test_grief_transition_gold_star.py",
        "tests/test_smallest_faithful_action_gold_star.py",
        "tests/test_map_framework_witness_essay_practical_guide_gold_star.py",
        "tests/fixtures/general-guide-map-framework-witness-essay-practical-guide-gold-star-2026-12-02.json",
        "tests/test_human_discernment_preservation_gold_star.py",
        "tests/fixtures/general-guide-human-discernment-preservation-gold-star-2026-12-02.json",
    }

    for event in ("pull_request", "push"):
        paths = set(_event_paths(workflow_text, event))
        assert required <= paths, (
            f"{event} path filter is missing: {sorted(required - paths)}"
        )
