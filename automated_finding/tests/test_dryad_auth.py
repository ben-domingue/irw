"""dryad_auth (2026-12-16): anonymous unless a token or client id/secret is configured."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import dryad_auth  # noqa: E402

UA = {"User-Agent": "x"}


def _clean(monkeypatch, tmp_path):
    for k in ("DRYAD_TOKEN", "DRYAD_CLIENT_ID", "DRYAD_CLIENT_SECRET"):
        monkeypatch.delenv(k, raising=False)
    monkeypatch.setattr(dryad_auth, "ENV_FILE", tmp_path / "missing.env")
    dryad_auth._cache.update(token=None, expires=0.0, warned=False)


def test_anonymous_by_default(monkeypatch, tmp_path):
    _clean(monkeypatch, tmp_path)
    assert dryad_auth.dryad_headers(UA) == UA


def test_env_token_wins(monkeypatch, tmp_path):
    _clean(monkeypatch, tmp_path)
    monkeypatch.setenv("DRYAD_TOKEN", "abc")
    assert dryad_auth.dryad_headers(UA)["Authorization"] == "Bearer abc"
    assert "Authorization" not in UA


def test_client_credentials_from_file_are_exchanged_and_cached(monkeypatch, tmp_path):
    _clean(monkeypatch, tmp_path)
    f = tmp_path / "dryad.env"
    f.write_text("export DRYAD_CLIENT_ID=id1\nDRYAD_CLIENT_SECRET='s1'\n")
    monkeypatch.setattr(dryad_auth, "ENV_FILE", f)
    calls = []

    class R:
        def raise_for_status(self): pass
        def json(self): return {"access_token": "tok9", "expires_in": 36000}

    def post(url, timeout, data):
        calls.append(data)
        return R()

    monkeypatch.setattr(dryad_auth.requests, "post", post)
    assert dryad_auth.dryad_token() == "tok9"
    assert dryad_auth.dryad_token() == "tok9"
    assert len(calls) == 1 and calls[0]["client_id"] == "id1" and calls[0]["client_secret"] == "s1"


def test_token_failure_falls_back_to_anonymous(monkeypatch, tmp_path):
    _clean(monkeypatch, tmp_path)
    monkeypatch.setenv("DRYAD_CLIENT_ID", "a")
    monkeypatch.setenv("DRYAD_CLIENT_SECRET", "b")

    def post(*a, **k):
        raise dryad_auth.requests.ConnectionError("down")

    monkeypatch.setattr(dryad_auth.requests, "post", post)
    assert dryad_auth.dryad_headers(UA) == UA
