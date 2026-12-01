from pathlib import Path


def test_safety_production_monitor_checks_non_secret_application_readiness():
    workflow = (
        Path(__file__).parents[1]
        / ".github"
        / "workflows"
        / "safety-production-readiness.yml"
    ).read_text(encoding="utf-8")
    assert 'cron: "*/10 * * * *"' in workflow
    assert "https://living-archive-backend.onrender.com/safety/readiness" in workflow
    assert "https://living-archive-backend-mirror.onrender.com/safety/readiness" in workflow
    for field in (
        "safety_execution_ready",
        "deterministic_safety_loaded",
        "authenticated_continuity_available",
        "token_round_trip",
        "emergency_intelligence_reachability",
        "not_probed",
    ):
        assert field in workflow
    assert "SAFETY_SESSION_SECRET" not in workflow
    assert "secret material" in workflow


def test_mirror_is_not_woken_by_the_recurring_primary_monitor():
    workflow = (
        Path(__file__).parents[1]
        / ".github"
        / "workflows"
        / "safety-production-readiness.yml"
    ).read_text(encoding="utf-8")
    mirror_job = workflow.split("  mirror-readiness:", 1)[1]
    assert "github.event_name == 'push' || github.event_name == 'workflow_dispatch'" in mirror_job
    assert "schedule" not in mirror_job
