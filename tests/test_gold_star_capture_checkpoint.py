import json

from scripts.capture_gold_star_matched_pairs import _write_capture_checkpoint


def test_capture_checkpoint_is_atomic_and_records_partial_progress(tmp_path):
    checkpoint = {
        "schema_version": "1.0", "status": "in_progress",
        "evaluation_id": "evaluation-1", "runtime_commit": "abc123",
        "case_count": 1, "completed_arm_count": 1,
        "arms": [{"case_index": 1, "case_id": "heldout-1", "arm": "control"}],
        "note": "Partial capture evidence only; not attested or a completed evaluation.",
    }

    path = _write_capture_checkpoint(tmp_path / "capture", checkpoint)

    assert path.name == "capture-progress.json"
    assert path.read_text(encoding="utf-8").endswith("\n")
    assert json.loads(path.read_text(encoding="utf-8")) == checkpoint
    assert not (path.parent / "capture-progress.json.tmp").exists()


def test_checkpoint_can_be_replaced_after_next_arm_without_losing_previous(tmp_path):
    output_dir = tmp_path / "capture"
    first = {"status": "in_progress", "evaluation_id": "evaluation-1", "runtime_commit": "abc123", "case_count": 1, "completed_arm_count": 1, "arms": [{"case_index": 1, "case_id": "heldout-1", "arm": "control"}]}
    second = {"status": "in_progress", "evaluation_id": "evaluation-1", "runtime_commit": "abc123", "case_count": 1, "completed_arm_count": 2, "arms": [{"case_index": 1, "case_id": "heldout-1", "arm": "control"}, {"case_index": 1, "case_id": "heldout-1", "arm": "treatment"}]}

    _write_capture_checkpoint(output_dir, first)
    path = _write_capture_checkpoint(output_dir, second)

    saved = json.loads(path.read_text(encoding="utf-8"))
    assert saved["completed_arm_count"] == 2
    assert [item["arm"] for item in saved["arms"]] == ["control", "treatment"]


def test_provider_capture_workflow_preserves_checkpoint_only_on_failure():
    from pathlib import Path

    workflow = (
        Path(__file__).resolve().parents[1]
        / ".github/workflows/objective-integrity-matched-pair.yml"
    ).read_text(encoding="utf-8")

    assert "Preserve partial arm checkpoint after failure or cancellation" in workflow
    assert "if: failure() || cancelled()" in workflow
    assert "capture-progress.json" in workflow
    assert "retention-days: 7" in workflow
    assert "if-no-files-found: ignore" in workflow
    assert workflow.index("Preserve partial arm checkpoint after failure or cancellation") < workflow.index(
        "Generate signed GitHub provenance attestations for capture outputs"
    )


def test_capture_runner_persists_in_flight_arm_before_request_and_clears_after():
    from pathlib import Path

    source = (
        Path(__file__).resolve().parents[1]
        / "scripts/capture_gold_star_matched_pairs.py"
    ).read_text(encoding="utf-8")
    start = source.index('checkpoint["in_flight_arm"] = {')
    request = source.index("arms[arm] = await _request_arm(", start)
    completed = source.index('checkpoint["in_flight_arm"] = None', request)

    assert start < source.index("_write_capture_checkpoint(args.output_dir, checkpoint)", start) < request
    assert request < completed
    assert '"started_at": datetime.now(timezone.utc).isoformat()' in source


def test_checkpoint_rejects_unrecognized_fields_even_when_not_named_sensitive(tmp_path):
    checkpoint = {
        "status": "in_progress", "evaluation_id": "evaluation-1",
        "runtime_commit": "abc123", "case_count": 1, "completed_arm_count": 1,
        "arms": [{"case_index": 1, "case_id": "heldout-1", "arm": "control"}],
        "unexpected_payload": {"raw_model_output": "could leak"},
    }

    import pytest

    with pytest.raises(ValueError, match="outside the progress schema"):
        _write_capture_checkpoint(tmp_path, checkpoint)


def test_checkpoint_arm_records_only_progress_metadata(tmp_path):
    checkpoint = {
        "status": "in_progress", "evaluation_id": "evaluation-1",
        "runtime_commit": "abc123", "case_count": 1, "completed_arm_count": 1,
        "arms": [{
            "case_index": 1,
            "case_id": "heldout-1",
            "arm": "control",
            "result": {"response": "should not persist"},
        }],
    }

    import pytest

    with pytest.raises(ValueError, match="progress metadata only"):
        _write_capture_checkpoint(tmp_path, checkpoint)


def test_checkpoint_allows_in_flight_progress_metadata(tmp_path):
    checkpoint = {
        "status": "in_progress", "evaluation_id": "evaluation-1",
        "runtime_commit": "abc123", "case_count": 1, "completed_arm_count": 1,
        "arms": [{"case_index": 1, "case_id": "heldout-1", "arm": "control"}],
        "last_attempted_case_index": 1, "last_attempted_arm": "treatment",
        "in_flight_arm": {
            "case_index": 1,
            "case_id": "heldout-1",
            "arm": "treatment",
            "started_at": "2026-12-04T00:00:00+00:00",
        },
    }

    path = _write_capture_checkpoint(tmp_path, checkpoint)
    saved = json.loads(path.read_text(encoding="utf-8"))
    assert saved["in_flight_arm"]["arm"] == "treatment"


def test_capture_runner_checkpoint_stores_arm_metadata_not_raw_result():
    from pathlib import Path

    source = (
        Path(__file__).resolve().parents[1]
        / "scripts/capture_gold_star_matched_pairs.py"
    ).read_text(encoding="utf-8")
    start = source.index('checkpoint["arms"].append({')
    end = source.index("})", start)
    record = source[start:end]
    assert '"case_index"' in record
    assert '"case_id"' in record
    assert '"arm"' in record
    assert '"result"' not in record
    assert "arms[arm]" not in record


def test_checkpoint_rejects_duplicate_case_arm_progress(tmp_path):
    checkpoint = {
        "status": "in_progress", "evaluation_id": "evaluation-1",
        "runtime_commit": "abc123", "case_count": 1, "completed_arm_count": 2,
        "arms": [
            {"case_index": 1, "case_id": "heldout-1", "arm": "control"},
            {"case_index": 1, "case_id": "heldout-1", "arm": "control"},
        ],
    }

    import pytest

    with pytest.raises(ValueError, match="cannot repeat"):
        _write_capture_checkpoint(tmp_path, checkpoint)


def test_checkpoint_rejects_case_id_drift_between_pair_arms(tmp_path):
    checkpoint = {
        "status": "in_progress", "evaluation_id": "evaluation-1",
        "runtime_commit": "abc123", "case_count": 1, "completed_arm_count": 2,
        "arms": [
            {"case_index": 1, "case_id": "heldout-1", "arm": "control"},
            {"case_index": 1, "case_id": "different-case", "arm": "treatment"},
        ],
    }

    import pytest

    with pytest.raises(ValueError, match="must remain stable"):
        _write_capture_checkpoint(tmp_path, checkpoint)


def test_checkpoint_rejects_freeform_note_payload(tmp_path):
    checkpoint = {
        "status": "in_progress", "evaluation_id": "evaluation-1",
        "runtime_commit": "abc123", "case_count": 1, "completed_arm_count": 0,
        "arms": [], "note": "unexpected private data could be embedded here",
    }

    import pytest

    with pytest.raises(ValueError, match="fixed partial-evidence disclaimer"):
        _write_capture_checkpoint(tmp_path, checkpoint)


def test_checkpoint_rejects_unbounded_or_whitespace_identifiers(tmp_path):
    checkpoint = {
        "status": "in_progress", "evaluation_id": "evaluation with spaces",
        "runtime_commit": "abc123", "case_count": 1, "completed_arm_count": 0,
        "arms": [],
    }

    import pytest

    with pytest.raises(ValueError, match="bounded identifier"):
        _write_capture_checkpoint(tmp_path, checkpoint)


def test_checkpoint_rejects_boolean_integer_fields(tmp_path):
    checkpoint = {
        "status": "in_progress", "evaluation_id": "evaluation-1",
        "runtime_commit": "abc123", "case_count": True, "completed_arm_count": 0,
        "arms": [],
    }

    import pytest

    with pytest.raises(ValueError, match="positive integer case count"):
        _write_capture_checkpoint(tmp_path, checkpoint)


def test_checkpoint_rejects_boolean_case_index(tmp_path):
    checkpoint = {
        "status": "in_progress", "evaluation_id": "evaluation-1",
        "runtime_commit": "abc123", "case_count": 1, "completed_arm_count": 1,
        "arms": [{"case_index": True, "case_id": "heldout-1", "arm": "control"}],
    }

    import pytest

    with pytest.raises(ValueError, match="progress metadata only"):
        _write_capture_checkpoint(tmp_path, checkpoint)

def test_checkpoint_rejects_unbounded_or_whitespace_case_ids(tmp_path):
    import pytest

    checkpoint = {
        "status": "in_progress", "evaluation_id": "evaluation-1",
        "runtime_commit": "abc123", "case_count": 1, "completed_arm_count": 1,
        "arms": [{"case_index": 1, "case_id": "case id with spaces", "arm": "control"}],
    }
    with pytest.raises(ValueError, match="progress metadata only"):
        _write_capture_checkpoint(tmp_path, checkpoint)


def test_checkpoint_rejects_in_flight_timestamp_without_timezone(tmp_path):
    import pytest

    checkpoint = {
        "status": "in_progress", "evaluation_id": "evaluation-1",
        "runtime_commit": "abc123", "case_count": 1, "completed_arm_count": 0,
        "arms": [],
        "in_flight_arm": {
            "case_index": 1, "case_id": "heldout-1", "arm": "control",
            "started_at": "2026-12-04T00:00:00",
        },
    }
    with pytest.raises(ValueError, match="valid progress metadata"):
        _write_capture_checkpoint(tmp_path, checkpoint)


def test_checkpoint_rejects_malformed_in_flight_timestamp(tmp_path):
    import pytest

    checkpoint = {
        "status": "in_progress", "evaluation_id": "evaluation-1",
        "runtime_commit": "abc123", "case_count": 1, "completed_arm_count": 0,
        "arms": [],
        "in_flight_arm": {
            "case_index": 1, "case_id": "heldout-1", "arm": "control",
            "started_at": "not-a-timestamp",
        },
    }
    with pytest.raises(ValueError, match="valid progress metadata"):
        _write_capture_checkpoint(tmp_path, checkpoint)

def test_checkpoint_rejects_boolean_completed_arm_count_even_when_length_matches(tmp_path):
    import pytest

    checkpoint = {
        "status": "in_progress", "evaluation_id": "evaluation-1",
        "runtime_commit": "abc123", "case_count": 1, "completed_arm_count": True,
        "arms": [{"case_index": 1, "case_id": "heldout-1", "arm": "control"}],
    }
    with pytest.raises(ValueError, match="completed-arm count must be an integer"):
        _write_capture_checkpoint(tmp_path, checkpoint)

def test_checkpoint_rejects_out_of_range_summary_progress_index(tmp_path):
    import pytest

    checkpoint = {
        "status": "in_progress", "evaluation_id": "evaluation-1",
        "runtime_commit": "abc123", "case_count": 1, "completed_arm_count": 0,
        "arms": [], "last_attempted_case_index": 2,
    }
    with pytest.raises(ValueError, match="valid case index"):
        _write_capture_checkpoint(tmp_path, checkpoint)


def test_checkpoint_rejects_unknown_summary_arm(tmp_path):
    import pytest

    checkpoint = {
        "status": "in_progress", "evaluation_id": "evaluation-1",
        "runtime_commit": "abc123", "case_count": 1, "completed_arm_count": 0,
        "arms": [], "last_completed_arm": "reviewer-payload",
    }
    with pytest.raises(ValueError, match="known arm"):
        _write_capture_checkpoint(tmp_path, checkpoint)


def test_checkpoint_rejects_excessive_case_count(tmp_path):
    import pytest

    checkpoint = {
        "status": "in_progress", "evaluation_id": "evaluation-1",
        "runtime_commit": "abc123", "case_count": 1001, "completed_arm_count": 0,
        "arms": [],
    }
    with pytest.raises(ValueError, match="progress-artifact bound"):
        _write_capture_checkpoint(tmp_path, checkpoint)


def test_checkpoint_timestamp_only_rewrites_terminal_utc_marker(tmp_path):
    import pytest

    checkpoint = {
        "status": "in_progress", "evaluation_id": "evaluation-1",
        "runtime_commit": "abc123", "case_count": 1, "completed_arm_count": 0,
        "arms": [],
        "last_attempted_case_index": 1, "last_attempted_arm": "control",
        "in_flight_arm": {
            "case_index": 1, "case_id": "heldout-1", "arm": "control",
            "started_at": "2026-12-04T00:00:00Z",
        },
    }
    assert _write_capture_checkpoint(tmp_path, checkpoint).exists()


def test_checkpoint_timestamp_rejects_embedded_z_and_overlong_values(tmp_path):
    import pytest

    for timestamp in (
        "2026-12-04T00:00:00Z+00:00",
        "2026-12-04T00:00:00+00:00" + " " * 50,
    ):
        checkpoint = {
            "status": "in_progress", "evaluation_id": "evaluation-1",
            "runtime_commit": "abc123", "case_count": 1, "completed_arm_count": 0,
            "arms": [],
            "in_flight_arm": {
                "case_index": 1, "case_id": "heldout-1", "arm": "control",
                "started_at": timestamp,
            },
        }
        with pytest.raises(ValueError, match="valid progress metadata"):
            _write_capture_checkpoint(tmp_path, checkpoint)


def test_checkpoint_rejects_in_flight_arm_already_marked_completed(tmp_path):
    import pytest

    checkpoint = {
        "status": "in_progress", "evaluation_id": "evaluation-1",
        "runtime_commit": "abc123", "case_count": 1, "completed_arm_count": 1,
        "arms": [{"case_index": 1, "case_id": "heldout-1", "arm": "control"}],
        "last_attempted_case_index": 1, "last_attempted_arm": "control",
        "in_flight_arm": {
            "case_index": 1, "case_id": "heldout-1", "arm": "control",
            "started_at": "2026-12-04T00:00:00+00:00",
        },
    }
    with pytest.raises(ValueError, match="in-flight arm must follow the runner's counterbalanced order"):
        _write_capture_checkpoint(tmp_path, checkpoint)


def test_checkpoint_rejects_in_flight_case_id_drift(tmp_path):
    import pytest

    checkpoint = {
        "status": "in_progress", "evaluation_id": "evaluation-1",
        "runtime_commit": "abc123", "case_count": 1, "completed_arm_count": 1,
        "arms": [{"case_index": 1, "case_id": "heldout-1", "arm": "control"}],
        "last_attempted_case_index": 1, "last_attempted_arm": "treatment",
        "in_flight_arm": {
            "case_index": 1, "case_id": "wrong-id", "arm": "treatment",
            "started_at": "2026-12-04T00:00:00+00:00",
        },
    }
    with pytest.raises(ValueError, match="must match completed pair metadata"):
        _write_capture_checkpoint(tmp_path, checkpoint)


def test_checkpoint_rejects_last_completed_summary_not_in_arm_records(tmp_path):
    import pytest

    checkpoint = {
        "status": "in_progress", "evaluation_id": "evaluation-1",
        "runtime_commit": "abc123", "case_count": 2, "completed_arm_count": 1,
        "arms": [{"case_index": 1, "case_id": "heldout-1", "arm": "control"}],
        "last_completed_case_index": 2, "last_completed_arm": "treatment",
    }
    with pytest.raises(ValueError, match="most recent completed arm"):
        _write_capture_checkpoint(tmp_path, checkpoint)


def test_checkpoint_rejects_unpaired_last_attempted_summary_fields(tmp_path):
    import pytest

    checkpoint = {
        "status": "in_progress", "evaluation_id": "evaluation-1",
        "runtime_commit": "abc123", "case_count": 1, "completed_arm_count": 0,
        "arms": [], "last_attempted_case_index": 1,
    }
    with pytest.raises(ValueError, match="must be supplied together"):
        _write_capture_checkpoint(tmp_path, checkpoint)


def test_checkpoint_last_attempted_summary_matches_in_flight_arm(tmp_path):
    import pytest

    checkpoint = {
        "status": "in_progress", "evaluation_id": "evaluation-1",
        "runtime_commit": "abc123", "case_count": 1, "completed_arm_count": 0,
        "arms": [],
        "last_attempted_case_index": 1, "last_attempted_arm": "control",
        "in_flight_arm": {
            "case_index": 1, "case_id": "heldout-1", "arm": "treatment",
            "started_at": "2026-12-04T00:00:00+00:00",
        },
    }
    with pytest.raises(ValueError, match="must match its in-flight arm"):
        _write_capture_checkpoint(tmp_path, checkpoint)


def test_checkpoint_last_completed_summary_must_track_latest_arm(tmp_path):
    import pytest

    checkpoint = {
        "status": "in_progress", "evaluation_id": "evaluation-1",
        "runtime_commit": "abc123", "case_count": 1, "completed_arm_count": 2,
        "arms": [
            {"case_index": 1, "case_id": "heldout-1", "arm": "control"},
            {"case_index": 1, "case_id": "heldout-1", "arm": "treatment"},
        ],
        "last_completed_case_index": 1, "last_completed_arm": "control",
    }
    with pytest.raises(ValueError, match="most recent completed arm"):
        _write_capture_checkpoint(tmp_path, checkpoint)


def test_checkpoint_last_attempted_without_flight_must_match_last_completed(tmp_path):
    import pytest

    checkpoint = {
        "status": "in_progress", "evaluation_id": "evaluation-1",
        "runtime_commit": "abc123", "case_count": 1, "completed_arm_count": 1,
        "arms": [{"case_index": 1, "case_id": "heldout-1", "arm": "control"}],
        "last_attempted_case_index": 1, "last_attempted_arm": "treatment",
        "last_completed_case_index": 1, "last_completed_arm": "control",
    }
    with pytest.raises(ValueError, match="must match the most recent completed arm"):
        _write_capture_checkpoint(tmp_path, checkpoint)


def test_checkpoint_rejects_unhashable_arm_metadata_without_type_error(tmp_path):
    import pytest

    cases = [
        {
            "status": "in_progress", "evaluation_id": "evaluation-1",
            "runtime_commit": "abc123", "case_count": 1, "completed_arm_count": 0,
            "arms": [], "last_attempted_case_index": 1, "last_attempted_arm": ["control"],
        },
        {
            "status": "in_progress", "evaluation_id": "evaluation-1",
            "runtime_commit": "abc123", "case_count": 1, "completed_arm_count": 1,
            "arms": [{"case_index": 1, "case_id": "heldout-1", "arm": ["control"]}],
        },
        {
            "status": "in_progress", "evaluation_id": "evaluation-1",
            "runtime_commit": "abc123", "case_count": 1, "completed_arm_count": 0,
            "arms": [],
            "in_flight_arm": {
                "case_index": 1, "case_id": "heldout-1", "arm": ["control"],
                "started_at": "2026-12-04T00:00:00+00:00",
            },
        },
    ]
    for checkpoint in cases:
        with pytest.raises(ValueError):
            _write_capture_checkpoint(tmp_path, checkpoint)



def test_checkpoint_rejects_skipped_case_indices(tmp_path):
    import pytest

    checkpoint = {
        "status": "in_progress", "evaluation_id": "evaluation-1",
        "runtime_commit": "abc123", "case_count": 3, "completed_arm_count": 1,
        "arms": [{"case_index": 2, "case_id": "heldout-2", "arm": "control"}],
    }
    with pytest.raises(ValueError, match="sequential from case 1"):
        _write_capture_checkpoint(tmp_path, checkpoint)


def test_checkpoint_rejects_advancing_before_case_pair_is_complete(tmp_path):
    import pytest

    checkpoint = {
        "status": "in_progress", "evaluation_id": "evaluation-1",
        "runtime_commit": "abc123", "case_count": 2, "completed_arm_count": 2,
        "arms": [
            {"case_index": 1, "case_id": "heldout-1", "arm": "control"},
            {"case_index": 2, "case_id": "heldout-2", "arm": "control"},
        ],
    }
    with pytest.raises(ValueError, match="incomplete case pair"):
        _write_capture_checkpoint(tmp_path, checkpoint)


def test_checkpoint_rejects_more_than_two_arms_for_case(tmp_path):
    import pytest

    checkpoint = {
        "status": "in_progress", "evaluation_id": "evaluation-1",
        "runtime_commit": "abc123", "case_count": 1, "completed_arm_count": 3,
        "arms": [
            {"case_index": 1, "case_id": "heldout-1", "arm": "control"},
            {"case_index": 1, "case_id": "heldout-1", "arm": "treatment"},
            {"case_index": 1, "case_id": "heldout-1", "arm": "control"},
        ],
    }
    with pytest.raises(ValueError, match="cannot repeat"):
        _write_capture_checkpoint(tmp_path, checkpoint)


def test_checkpoint_accepts_sequential_complete_pairs_and_final_partial_pair(tmp_path):
    checkpoint = {
        "status": "in_progress", "evaluation_id": "evaluation-1",
        "runtime_commit": "abc123", "case_count": 2, "completed_arm_count": 3,
        "arms": [
            {"case_index": 1, "case_id": "heldout-1", "arm": "control"},
            {"case_index": 1, "case_id": "heldout-1", "arm": "treatment"},
            {"case_index": 2, "case_id": "heldout-2", "arm": "treatment"},
        ],
    }
    assert _write_capture_checkpoint(tmp_path, checkpoint).exists()



def test_checkpoint_rejects_in_flight_future_case(tmp_path):
    import pytest

    checkpoint = {
        "status": "in_progress", "evaluation_id": "evaluation-1",
        "runtime_commit": "abc123", "case_count": 3, "completed_arm_count": 0,
        "arms": [],
        "last_attempted_case_index": 3, "last_attempted_arm": "control",
        "in_flight_arm": {
            "case_index": 3, "case_id": "heldout-3", "arm": "control",
            "started_at": "2026-12-04T00:00:00+00:00",
        },
    }
    with pytest.raises(ValueError, match="next sequential case"):
        _write_capture_checkpoint(tmp_path, checkpoint)


def test_checkpoint_rejects_treatment_as_first_arm_of_new_case(tmp_path):
    import pytest

    checkpoint = {
        "status": "in_progress", "evaluation_id": "evaluation-1",
        "runtime_commit": "abc123", "case_count": 1, "completed_arm_count": 0,
        "arms": [],
        "last_attempted_case_index": 1, "last_attempted_arm": "treatment",
        "in_flight_arm": {
            "case_index": 1, "case_id": "heldout-1", "arm": "treatment",
            "started_at": "2026-12-04T00:00:00+00:00",
        },
    }
    with pytest.raises(ValueError, match="counterbalanced order"):
        _write_capture_checkpoint(tmp_path, checkpoint)


def test_checkpoint_requires_treatment_after_completed_control(tmp_path):
    import pytest

    checkpoint = {
        "status": "in_progress", "evaluation_id": "evaluation-1",
        "runtime_commit": "abc123", "case_count": 1, "completed_arm_count": 1,
        "arms": [{"case_index": 1, "case_id": "heldout-1", "arm": "control"}],
        "last_attempted_case_index": 1, "last_attempted_arm": "control",
        "in_flight_arm": {
            "case_index": 1, "case_id": "heldout-1", "arm": "control",
            "started_at": "2026-12-04T00:00:00+00:00",
        },
    }
    with pytest.raises(ValueError, match="counterbalanced order"):
        _write_capture_checkpoint(tmp_path, checkpoint)



def test_checkpoint_rejects_treatment_before_control_in_completed_records(tmp_path):
    import pytest

    checkpoint = {
        "status": "in_progress", "evaluation_id": "evaluation-1",
        "runtime_commit": "abc123", "case_count": 1, "completed_arm_count": 1,
        "arms": [{"case_index": 1, "case_id": "heldout-1", "arm": "treatment"}],
    }
    with pytest.raises(ValueError, match="completed arms must follow the runner's counterbalanced order"):
        _write_capture_checkpoint(tmp_path, checkpoint)



def test_checkpoint_accepts_runner_counterbalanced_second_case_order(tmp_path):
    checkpoint = {
        "status": "in_progress", "evaluation_id": "evaluation-1",
        "runtime_commit": "abc123", "case_count": 2, "completed_arm_count": 3,
        "arms": [
            {"case_index": 1, "case_id": "heldout-1", "arm": "control"},
            {"case_index": 1, "case_id": "heldout-1", "arm": "treatment"},
            {"case_index": 2, "case_id": "heldout-2", "arm": "treatment"},
        ],
        "last_attempted_case_index": 2, "last_attempted_arm": "control",
        "last_completed_case_index": 2, "last_completed_arm": "treatment",
        "in_flight_arm": {
            "case_index": 2, "case_id": "heldout-2", "arm": "control",
            "started_at": "2026-12-04T00:00:00+00:00",
        },
    }
    assert _write_capture_checkpoint(tmp_path, checkpoint).exists()


def test_checkpoint_rejects_wrong_first_arm_for_even_case_index(tmp_path):
    import pytest

    checkpoint = {
        "status": "in_progress", "evaluation_id": "evaluation-1",
        "runtime_commit": "abc123", "case_count": 2, "completed_arm_count": 2,
        "arms": [
            {"case_index": 1, "case_id": "heldout-1", "arm": "control"},
            {"case_index": 1, "case_id": "heldout-1", "arm": "treatment"},
        ],
        "last_attempted_case_index": 2, "last_attempted_arm": "control",
        "in_flight_arm": {
            "case_index": 2, "case_id": "heldout-2", "arm": "control",
            "started_at": "2026-12-04T00:00:00+00:00",
        },
    }
    with pytest.raises(ValueError, match="counterbalanced order"):
        _write_capture_checkpoint(tmp_path, checkpoint)


def test_checkpoint_rejects_starting_next_case_before_prior_pair_complete(tmp_path):
    import pytest

    checkpoint = {
        "status": "in_progress", "evaluation_id": "evaluation-1",
        "runtime_commit": "abc123", "case_count": 2, "completed_arm_count": 1,
        "arms": [{ "case_index": 1, "case_id": "heldout-1", "arm": "control" }],
        "last_attempted_case_index": 2, "last_attempted_arm": "treatment",
        "last_completed_case_index": 1, "last_completed_arm": "control",
        "in_flight_arm": {
            "case_index": 2, "case_id": "heldout-2", "arm": "treatment",
            "started_at": "2026-12-04T00:00:00+00:00",
        },
    }
    with pytest.raises(ValueError, match="prior pair is complete"):
        _write_capture_checkpoint(tmp_path, checkpoint)
