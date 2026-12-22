"""Characterize current active-active delegation lineage and ambiguity.

Only synthetic counterpart responses are used; no network request is made.
"""
import json

import provider_bank


def _configure(monkeypatch):
    monkeypatch.setenv("USE_PROVIDER_BANK_SHARED_SECRET", "synthetic-secret")
    monkeypatch.setenv("USE_SERVER_ROLE", "primary")
    monkeypatch.delenv("RENDER_GIT_COMMIT", raising=False)
    monkeypatch.setenv(
        "USE_COUNTERPART_PROVIDER_URL",
        "https://counterpart.synthetic.invalid/api/active-active-guide-capability",
    )


def test_active_active_success_has_no_parent_child_execution_ids(monkeypatch):
    _configure(monkeypatch)

    class Response:
        def read(self):
            return json.dumps({
                "ok": True,
                "result": {"answer": "synthetic"},
                "provider": "synthetic-provider",
                "model": "synthetic-model",
            }).encode("utf-8")

        def __enter__(self):
            return self

        def __exit__(self, *args):
            return False

    monkeypatch.setattr(provider_bank, "urlopen", lambda request, timeout: Response())
    result = provider_bank._active_active_delegate(
        [{"role": "user", "content": "synthetic"}],
        32,
        lambda raw: json.loads(raw),
        "general_guide_composition",
        None,
        None,
    )

    assert result["server"] == "counterpart"
    assert result["provider"] == "counterpart:synthetic-provider"
    assert "parent_execution_id" not in result
    assert "child_execution_id" not in result
    assert "execution_id" not in result


def test_active_active_timeout_returns_none_without_terminal_receipt(monkeypatch):
    _configure(monkeypatch)
    calls = []

    def timeout(request, timeout):
        calls.append((request.get_method(), timeout))
        raise TimeoutError("synthetic response-loss ambiguity")

    monkeypatch.setattr(provider_bank, "urlopen", timeout)
    result = provider_bank._active_active_delegate(
        [{"role": "user", "content": "synthetic"}],
        32,
        lambda raw: json.loads(raw),
        "general_guide_composition",
        None,
        None,
    )

    assert result is None
    assert len(calls) == 1
    assert calls[0][0] == "POST"
