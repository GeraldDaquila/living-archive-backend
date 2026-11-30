
import pytest

from scripts.validate_gold_star_registry import validate_new_approval_live_render_evidence


def _candidate():
    return {
        "benchmark_id": "candidate",
        "status": "USER_APPROVED_GOLD_STANDARD",
        "query": "A visitor question?",
        "expected_doorway": {
            "title": "Fractal Systems Diagnostic",
            "url": "https://geralddaquila.com/fractal-systems-diagnostic/",
        },
        "provenance": {
            "live_render_verification": {
                "status": "USER_SUPPLIED_PRE_ADMISSION_LIVE_VISITOR_SCREENSHOT_REVIEWED",
                "visitor_question": "A visitor question?",
                "screenshot_filename": "live-render.png",
                "screenshot_sha256": "a" * 64,
                "doorway_title": "Fractal Systems Diagnostic",
                "doorway_url": "https://geralddaquila.com/fractal-systems-diagnostic/",
                "doorway_verified_permalink": "https://geralddaquila.com/fractal-systems-diagnostic/",
            }
        },
    }


def test_new_approval_requires_pre_admission_screenshot_and_exact_doorway_parity():
    assert validate_new_approval_live_render_evidence([_candidate()], []) == [_candidate()]


def test_new_approval_fails_when_doorway_differs_from_live_screenshot():
    record = _candidate()
    record["provenance"]["live_render_verification"]["doorway_url"] = (
        "https://geralddaquila.com/another-page/"
    )
    with pytest.raises(SystemExit, match="live screenshot doorway does not match"):
        validate_new_approval_live_render_evidence([record], [])


def test_new_approval_fails_when_screenshot_is_only_post_admission():
    record = _candidate()
    record["provenance"]["live_render_verification"]["status"] = (
        "USER_SUPPLIED_POST_ADMISSION_LIVE_VISITOR_SCREENSHOT_REVIEWED"
    )
    with pytest.raises(SystemExit, match="pre-admission user-reviewed live screenshot"):
        validate_new_approval_live_render_evidence([record], [])


def test_existing_approved_records_are_grandfathered_by_the_baseline():
    record = _candidate()
    assert validate_new_approval_live_render_evidence([record], [record]) == []
