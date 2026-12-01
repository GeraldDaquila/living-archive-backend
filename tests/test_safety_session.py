import safety_session


def test_signed_safety_session_round_trip(monkeypatch):
    monkeypatch.setattr(safety_session, "_SECRET", b"test-secret")
    token = safety_session.issue_safety_session(
        state="acute_contact",
        question="Can you contact emergency or crisis support now?",
        request_id="request-1",
    )
    verified = safety_session.verify_safety_session(token)
    assert verified == {
        "state": "acute_contact",
        "question": "Can you contact emergency or crisis support now?",
    }


def test_tampered_safety_session_is_rejected(monkeypatch):
    monkeypatch.setattr(safety_session, "_SECRET", b"test-secret")
    token = safety_session.issue_safety_session(
        state="acute",
        question="Have you moved away from anything you could use to hurt yourself?",
    )
    prefix, payload, signature = token.split(".")
    replacement = "A" if signature[0] != "A" else "B"
    tampered = f"{prefix}.{payload}.{replacement}{signature[1:]}"
    assert tampered != token
    assert safety_session.verify_safety_session(tampered) is None


def test_noncanonical_base64url_signature_pad_bits_are_rejected(monkeypatch):
    import base64

    monkeypatch.setattr(safety_session, "_SECRET", b"test-secret")
    token = safety_session.issue_safety_session(
        state="acute",
        question="Can you reach immediate support?",
    )
    prefix, payload, signature = token.split(".")
    alphabet = "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789-_"
    last_index = alphabet.index(signature[-1])
    alternate_index = (last_index & 0b111100) | ((last_index ^ 0b0001) & 0b000011)
    alternate_last = alphabet[alternate_index]
    assert alternate_last != signature[-1]
    original_bytes = base64.urlsafe_b64decode(signature + "=" * (-len(signature) % 4))
    alternate_signature = signature[:-1] + alternate_last
    alternate_bytes = base64.urlsafe_b64decode(
        alternate_signature + "=" * (-len(alternate_signature) % 4)
    )
    assert alternate_bytes == original_bytes

    tampered = f"{prefix}.{payload}.{alternate_signature}"
    assert safety_session.verify_safety_session(tampered) is None


def test_safety_session_contains_no_visitor_text(monkeypatch):
    monkeypatch.setattr(safety_session, "_SECRET", b"test-secret")
    visitor_text = "I don't want to live anymore and here is private detail"
    token = safety_session.issue_safety_session(
        state="current",
        question="Do you think you might act on these thoughts right now?",
        request_id=visitor_text,
    )
    assert visitor_text not in token


def test_missing_secret_fails_closed(monkeypatch):
    monkeypatch.setattr(safety_session, "_SECRET", b"")
    assert safety_session.safety_session_available() is False
    assert safety_session.issue_safety_session(
        state="acute", question="Can you reach immediate support?"
    ) == ""
    assert safety_session.verify_safety_session("ss1.invalid.invalid") is None


def test_expired_safety_session_is_rejected(monkeypatch):
    monkeypatch.setattr(safety_session, "_SECRET", b"test-secret")
    monkeypatch.setattr(safety_session.time, "time", lambda: 1_000)
    token = safety_session.issue_safety_session(
        state="current", question="Are you safe right now?"
    )
    monkeypatch.setattr(
        safety_session.time, "time",
        lambda: 1_000 + safety_session.SAFETY_SESSION_TTL_SECONDS + 1,
    )
    assert safety_session.verify_safety_session(token) is None


def test_primary_issued_token_verifies_on_mirror_with_shared_secret(monkeypatch):
    primary_secret = b"shared-deployment-secret"
    monkeypatch.setattr(safety_session, "_SECRET", primary_secret)
    token = safety_session.issue_safety_session(
        state="acute_contact",
        question="Can you contact emergency support now?",
        request_id="primary-request",
    )

    # Simulate the independent Mirror process configured with the same secret.
    monkeypatch.setattr(safety_session, "_SECRET", bytes(primary_secret))
    assert safety_session.verify_safety_session(token) == {
        "state": "acute_contact",
        "question": "Can you contact emergency support now?",
    }


def test_primary_issued_token_is_rejected_on_mirror_with_different_secret(monkeypatch):
    monkeypatch.setattr(safety_session, "_SECRET", b"primary-secret")
    token = safety_session.issue_safety_session(
        state="acute_contact",
        question="Can you contact emergency support now?",
    )

    # A different replica secret must fail closed rather than accept the token.
    monkeypatch.setattr(safety_session, "_SECRET", b"mirror-secret")
    assert safety_session.verify_safety_session(token) is None


def test_snapshot_never_exposes_session_secret(monkeypatch):
    monkeypatch.setattr(safety_session, "_SECRET", b"do-not-expose-this")
    snapshot = safety_session.safety_session_snapshot()
    assert snapshot["available"] is True
    assert "secret" not in snapshot
    assert "do-not-expose-this" not in repr(snapshot)
