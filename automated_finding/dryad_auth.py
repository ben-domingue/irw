"""Optional Dryad API authentication for the automated_finding connectors.

Anonymous Dryad works for search but is rate-limited hard (the monthly repos
run lost most of its Dryad terms to 403s, 2026-11/12), and per-file downloads
are refused outright (401). A token fixes both. Same convention as the eco
repo's `download_dryad()`, plus a client-credentials path so unattended runs
renew their own token.

Resolution order (first hit wins; nothing configured = anonymous, as before):

  1. `DRYAD_TOKEN` in the environment: a bearer token copied from the Dryad
     account page. Valid about 10 hours, then Dryad answers 401.
  2. `DRYAD_CLIENT_ID` + `DRYAD_CLIENT_SECRET`, from the environment or from
     `~/.config/irw/dryad.env` (KEY=value lines, outside Dropbox, never in
     the repo). Exchanged at https://datadryad.org/oauth/token
     (grant_type=client_credentials) and renewed shortly before it expires.

Neither credential is ever written to disk or logged by this module.
"""
from __future__ import annotations

import os
import time
from pathlib import Path

import requests

TOKEN_URL = "https://datadryad.org/oauth/token"
ENV_FILE = Path.home() / ".config" / "irw" / "dryad.env"
_cache: dict = {"token": None, "expires": 0.0, "warned": False}


def _read_env_file(path: Path) -> dict:
    out = {}
    try:
        text = path.read_text()
    except OSError:
        return out
    for line in text.splitlines():
        line = line.strip()
        if line.startswith("export "):
            line = line[7:].lstrip()
        k, sep, v = line.partition("=")
        if sep:
            out[k.strip()] = v.strip().strip("'\"")
    return out


def _client_credentials() -> tuple[str, str] | None:
    cid = os.environ.get("DRYAD_CLIENT_ID")
    sec = os.environ.get("DRYAD_CLIENT_SECRET")
    if not (cid and sec):
        f = _read_env_file(ENV_FILE)
        cid, sec = cid or f.get("DRYAD_CLIENT_ID"), sec or f.get("DRYAD_CLIENT_SECRET")
    return (cid, sec) if cid and sec else None


def dryad_token() -> str | None:
    """A bearer token, or None to stay anonymous."""
    tok = os.environ.get("DRYAD_TOKEN")
    if tok:
        return tok
    if _cache["token"] and time.time() < _cache["expires"]:
        return _cache["token"]
    creds = _client_credentials()
    if not creds:
        return None
    try:
        r = requests.post(TOKEN_URL, timeout=30, data={
            "client_id": creds[0], "client_secret": creds[1],
            "grant_type": "client_credentials"})
        r.raise_for_status()
        j = r.json()
    except Exception as e:  # fall back to anonymous, say so once
        if not _cache["warned"]:
            print(f"[dryad] token request failed, continuing anonymously: "
                  f"{type(e).__name__}", flush=True)
            _cache["warned"] = True
        return None
    _cache["token"] = j.get("access_token")
    # renew 10 minutes early; Dryad's tokens currently last 10 h
    _cache["expires"] = time.time() + max(60, int(j.get("expires_in", 36000)) - 600)
    return _cache["token"]


def dryad_headers(base: dict) -> dict:
    """`base` plus an Authorization header when a token is available."""
    tok = dryad_token()
    return {**base, "Authorization": f"Bearer {tok}"} if tok else dict(base)


def is_dryad(url: str) -> bool:
    return "datadryad.org" in (url or "")
