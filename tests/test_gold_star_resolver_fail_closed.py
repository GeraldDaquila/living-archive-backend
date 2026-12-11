"""Gold Star resolver errors must fail closed at the USE visitor boundary."""
from pathlib import Path


def test_use_core_gold_star_resolver_error_returns_503_before_retrieval_or_model():
    source = (Path(__file__).resolve().parents[1] / "use_core.py").read_text(encoding="utf-8")
    start = source.index("async def handle_query(")
    end = source.index("\\n@app.", start + 10)
    handler = source[start:end]
    resolver = handler.index("resolve_exact_gold_standard(query_str)")
    except_block = handler.index("except Exception as gold_star_resolution_error:", resolver)
    fail_closed = handler.index('error_type": "gold_star_authority_resolution_failure"', except_block)
    retrieval = handler.index("fetch_canonical_context(query_str)")
    model = handler.index("generate_llm_response(")
    fallthrough_assignment = handler.find("exact_gold_standard = None", except_block)
    assert resolver < except_block < fail_closed < retrieval < model
    assert fallthrough_assignment == -1
    assert "return JSONResponse(" in handler[except_block:fail_closed]
    assert "status_code=503" in handler[except_block:fail_closed]


def test_use_core_successful_no_exact_gold_star_match_keeps_normal_path():
    source = (Path(__file__).resolve().parents[1] / "use_core.py").read_text(encoding="utf-8")
    start = source.index("async def handle_query(")
    end = source.index("\\n@app.", start + 10)
    handler = source[start:end]
    resolver = handler.index("resolve_exact_gold_standard(query_str)")
    retrieval = handler.index("fetch_canonical_context(query_str)")
    assert resolver < retrieval
    assert "if exact_gold_standard is not None:" in handler
    assert "else:\\n            context_data = fetch_canonical_context(query_str)" in handler
