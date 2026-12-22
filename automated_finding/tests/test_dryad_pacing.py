"""Dryad pacing and licence (2026-12-22): SPDX licence URLs, 429 waits, licence from the dataset."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import irw_batch_updated as b  # noqa: E402


class _Resp:
    def __init__(self, status=200, payload=None, headers=None):
        self.status_code, self._payload, self.headers = status, payload or {}, headers or {}

    def json(self):
        return self._payload

    def raise_for_status(self):
        if self.status_code >= 400:
            raise RuntimeError(f"HTTP {self.status_code}")


def test_spdx_licence_urls_are_recognised():
    assert b.check_license("https://spdx.org/licenses/CC0-1.0.html") == ("cc0", False, False)
    assert b.check_license("https://spdx.org/licenses/CC-BY-NC-ND-4.0.html")[1] is True


def test_dryad_api_get_waits_on_429_then_returns(monkeypatch):
    replies = [_Resp(429, headers={"Retry-After": "7"}), _Resp(200, {"ok": 1})]
    slept = []
    monkeypatch.setattr(b, "DOMAIN_DELAY", {"datadryad.org": 0})
    monkeypatch.setattr(b.requests, "get", lambda *a, **k: replies.pop(0))
    monkeypatch.setattr(b.time, "sleep", slept.append)
    assert b._dryad_api_get("https://datadryad.org/api/v2/x").json() == {"ok": 1}
    assert slept == [7.0]


def test_retry_after_is_capped_and_has_a_default():
    assert b._retry_after(_Resp(429, headers={"Retry-After": "99999"}), 0) == b.MAX_429_WAIT
    assert b._retry_after(_Resp(429), 1) == 240


def test_dryad_licence_comes_from_the_dataset(monkeypatch):
    def get(url, **k):
        if url.endswith("/versions"):
            return _Resp(200, {"_embedded": {"stash:versions": [
                {"_links": {"stash:files": {"href": "/api/v2/versions/1/files"}}}]}})
        if url.endswith("/files"):
            return _Resp(200, {"_embedded": {"stash:files": [
                {"path": "d.csv", "size": 10,
                 "_links": {"stash:download": {"href": "/api/v2/files/9/download"}}}]}})
        return _Resp(200, {"license": "https://spdx.org/licenses/CC0-1.0.html"})
    monkeypatch.setattr(b, "DOMAIN_DELAY", {"datadryad.org": 0})
    monkeypatch.setattr(b.requests, "get", get)
    files, lic, oversized = b._dryad_files("10.5061/dryad.x")
    assert files == [("https://datadryad.org/api/v2/files/9/download", "d.csv", 10)]
    assert b.check_license(lic)[0] == "cc0"
