from t4_source_precedence_evidence_contract import (
    build_t4_source_precedence_answer_basis,
    build_t4_source_precedence_retrieval_query,
    is_t4_source_precedence_question,
    select_t4_source_precedence_evidence,
)


QUESTION = (
    "If the Living Archive’s public explanation of a principle appears to differ "
    "from the original T4 Codex, which source governs, and how should the discrepancy be handled?"
)


def _protocol():
    return {
        "title": "Constitutional Retrieval Protocol",
        "url": "https://geralddaquila.com/constitutional-retrieval-protocol/",
        "content": (
            "Primary Constitutional Sources. Dedicated constitutional codices "
            "provide the strongest constitutional evidence. Translation after "
            "Recovery preserves the recovered architecture without altering meaning."
        ),
    }


def _register():
    return {
        "title": "Living Archive Constitutional Register",
        "url": "https://geralddaquila.com/living-archive-constitutional-register/",
        "content": (
            "The constitutional source corpus preserves originating constitutional texts. "
            "The Register does not replace those writings and provides a stable public vocabulary."
        ),
    }


def test_t4_precedence_query_is_recognized_and_expanded_for_canonical_retrieval():
    assert is_t4_source_precedence_question(QUESTION)
    query = build_t4_source_precedence_retrieval_query(QUESTION)
    assert "Constitutional Retrieval Protocol" in query
    assert "Living Archive Constitutional Register" in query
    assert "exact canonical source bodies" in query


def test_archive_attribution_requires_both_canonical_source_bodies():
    assert select_t4_source_precedence_evidence([_protocol()]) == []
    assert build_t4_source_precedence_answer_basis([_protocol()])["kind"] == "method_explanation"


def test_archive_attribution_passes_only_with_protocol_and_register_body_evidence():
    selected = select_t4_source_precedence_evidence([_protocol(), _register()])
    assert [item["title"] for item in selected] == [
        "Constitutional Retrieval Protocol",
        "Living Archive Constitutional Register",
    ]
    basis = build_t4_source_precedence_answer_basis(selected)
    assert basis["kind"] == "archive_supported"
    assert "does not certify the meaning of an unspecified Codex passage" in basis["explanation"]


def test_related_doorway_or_wrong_host_cannot_establish_source_provenance():
    wrong_host = dict(_protocol(), url="https://example.org/constitutional-retrieval-protocol/")
    wrong_same_host = dict(_protocol(), url="https://geralddaquila.com/another-protocol/")
    related_only = {
        "title": "Governance",
        "url": "https://geralddaquila.com/governance/",
        "content": "Governance is the faithful exercise of entrusted responsibility.",
    }
    assert select_t4_source_precedence_evidence([wrong_host, related_only, _register()]) == []
    assert select_t4_source_precedence_evidence([wrong_same_host, related_only, _register()]) == []
    assert build_t4_source_precedence_answer_basis([wrong_host, related_only, _register()])["kind"] == "method_explanation"


def test_bounded_wordpress_recovery_fetches_only_the_two_verified_canonical_pages(monkeypatch):
    import json
    from contextlib import contextmanager
    import urllib.request
    from t4_source_precedence_evidence_contract import fetch_t4_source_precedence_evidence

    protocol_body = (
        "<h2>Primary Constitutional Sources</h2>"
        "<p>Dedicated constitutional codices whose principal purpose is constitutional articulation.</p>"
        "<h2>Translation after Recovery</h2>"
        "<p>Translation follows retrieval. It does not determine retrieval.</p>"
    )
    register_body = (
        "<p>The constitutional source corpus preserves the originating constitutional texts "
        "in their own language and context. The Constitutional Register does not replace "
        "those writings. It provides a stable public vocabulary.</p>"
    )
    payloads = {
        73044: {"status": "publish", "link": "https://geralddaquila.com/constitutional-retrieval-protocol/",
                "title": {"rendered": "Constitutional Retrieval Protocol"},
                "content": {"rendered": protocol_body}},
        72846: {"status": "publish", "link": "https://geralddaquila.com/living-archive-constitutional-register/",
                "title": {"rendered": "Living Archive Constitutional Register"},
                "content": {"rendered": register_body}},
    }
    calls = []

    class Response:
        status = 200
        def __init__(self, payload):
            self.payload = payload
        def read(self):
            return json.dumps(self.payload).encode("utf-8")
        def __enter__(self):
            return self
        def __exit__(self, *args):
            return False

    def fake_urlopen(request, timeout):
        page_id = int(request.full_url.rsplit("/", 1)[1])
        calls.append((request.full_url, timeout))
        return Response(payloads[page_id])

    monkeypatch.setattr(urllib.request, "urlopen", fake_urlopen)
    evidence = fetch_t4_source_precedence_evidence(timeout=3.0)
    assert [item["title"] for item in evidence] == [
        "Constitutional Retrieval Protocol",
        "Living Archive Constitutional Register",
    ]
    assert len(calls) == 2
    assert all(call[1] <= 4.0 for call in calls)


def test_bounded_wordpress_recovery_fails_closed_on_wrong_canonical_identity(monkeypatch):
    import json
    import urllib.request
    from t4_source_precedence_evidence_contract import fetch_t4_source_precedence_evidence

    class Response:
        status = 200
        def read(self):
            return json.dumps({
                "status": "publish",
                "link": "https://geralddaquila.com/not-the-protocol/",
                "title": {"rendered": "Constitutional Retrieval Protocol"},
                "content": {"rendered": "Primary Constitutional Sources. Dedicated constitutional codices."},
            }).encode("utf-8")
        def __enter__(self):
            return self
        def __exit__(self, *args):
            return False

    monkeypatch.setattr(urllib.request, "urlopen", lambda *args, **kwargs: Response())
    assert fetch_t4_source_precedence_evidence(timeout=3.0) == []


CALIBRATION_Q1 = (
    "Explain the constitutional foundations of the Living Archive to an intelligent reader who has never encountered it. "
    "Identify the authoritative role of the T4 Codices, distinguish the Codices from the public Living Archive translation layer, "
    "and explain how a reader can verify whether an interpretation is faithful to its source."
)


def test_seven_question_calibration_q1_uses_the_same_canonical_source_evidence_gate():
    assert is_t4_source_precedence_question(CALIBRATION_Q1)
    query = build_t4_source_precedence_retrieval_query(CALIBRATION_Q1)
    assert "Constitutional Retrieval Protocol" in query
    assert "Living Archive Constitutional Register" in query
    assert "exact canonical source bodies" in query

    # The same exact source-body admission rule applies; Q1 recognition does
    # not weaken canonical identity, required passage, or two-source checks.
    assert build_t4_source_precedence_answer_basis([_protocol()])["kind"] == "method_explanation"
    assert build_t4_source_precedence_answer_basis([_protocol(), _register()])["kind"] == "archive_supported"


def test_q1_gate_does_not_capture_unrelated_translation_or_fidelity_questions():
    assert not is_t4_source_precedence_question(
        "Explain how translation works in a general language-learning context."
    )
    assert not is_t4_source_precedence_question(
        "Explain the constitutional foundations of an unrelated organization."
    )
