"""Structural regression guard for bounded visitor JSON response capture."""

from pathlib import Path
import main


def test_both_visitor_response_capture_seams_are_bounded_before_parse_or_finalize():
    source = Path(main.__file__).read_text(encoding="utf-8")
    assert main._GUIDE_MAX_VISITOR_RESPONSE_CAPTURE_BYTES == 2 * 1024 * 1024
    assert source.count("captured_response_bytes + len(chunk) > _GUIDE_MAX_VISITOR_RESPONSE_CAPTURE_BYTES") == 2
    assert source.count('"error":"visitor_response_too_large"') == 2
    assert source.count("captured_response_overflow = True") == 2

    inner = source[source.index("async def _send_with_final_visitor_boundary"):
                  source.index("await _FASTAPI_APP(scope, _use_replay_receive(raw_body)")]
    outer = source[source.index("async def _capture_json_response"):
                  source.index("await _use_request_boundary(scope, _use_replay_receive(raw_body)")]

    for boundary in (inner, outer):
        overflow = boundary.index("if captured_response_overflow:")
        parse = boundary.index("json.loads(raw_response.decode")
        assert overflow < parse
        assert "captured_chunks = []" in boundary[overflow:parse]


def test_inner_response_overflow_returns_before_answer_floor_and_cache_commit():
    source = Path(main.__file__).read_text(encoding="utf-8")
    inner = source[source.index("async def _send_with_final_visitor_boundary"):
                  source.index("await _FASTAPI_APP(scope, _use_replay_receive(raw_body)")]
    overflow = inner.index("if captured_response_overflow:")
    floor = inner.index("enforce_answerability_payload")
    cache_commit = inner.index("commit_pending_composition_cache")
    assert overflow < floor
    assert overflow < cache_commit


def test_outer_overflow_receipt_digest_matches_bounded_error_body_and_status():
    source = Path(main.__file__).read_text(encoding="utf-8")
    outer = source[source.index("async def _capture_json_response"):
                  source.index("await _use_request_boundary(scope, _use_replay_receive(raw_body)")]
    overflow = outer.index("if captured_response_overflow:")
    digest = outer.index("_gold_star_terminal_payload_sha256 = hashlib.sha256(bounded_error).hexdigest()")
    status = outer.index("_gold_star_terminal_status = _outer_status", overflow)
    send = outer.index('await send({"type": "http.response.body", "body": bounded_error')
    complete = outer.index("_gold_star_response_completed = True", overflow)
    assert overflow < digest < send < complete
    assert status < send
    assert "captured_chunks = []" in outer[overflow:send]
