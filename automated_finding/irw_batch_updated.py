"""
irw_batch.py
============
Runs the triage pipeline over a whole discovery file (e.g. irw_discovered.csv),
turning ~hundreds of candidate landing pages into one ranked triage summary.

Pipeline per candidate:
    landing-page URL  ->  RESOLVE to a real data file  ->  download
                      ->  triage_dataset()  ->  record flag + metadata

Why this is more than "loop 500 times":
  * RESOLVE   : discovery stored landing pages, not direct file links. Each
                repository exposes its files through a different API, so we
                resolve them per-source. This is the brittle part.
  * POLITE    : per-domain delay so we don't hammer (and get blocked by) a repo.
  * RESUMABLE : every result is checkpointed to disk. Re-running skips finished
                rows, so a Colab disconnect at row 450 doesn't waste the first 449.
  * HONEST FLAGS: at scale the biggest bucket is usually "couldn't get a usable
                file" — that gets its own flag instead of masquerading as
                'human_assistance'.

Flags produced:
    good              confident mapping + clean QC (still needs a human glance)
    human_assistance  got data, but mapping/QC needs a person
    no_usable_file    landing page had no resolvable tabular file
    file_too_large    tabular file exists but exceeds MAX_FILE_BYTES; flagged
                      for manual/future handling rather than downloaded
    download_failed   network/HTTP error fetching the file
    error             unexpected problem (message recorded)

USAGE — always start small, then scale:
    python irw_batch.py irw_discovered.csv --limit 5      # test on 5 first!
    python irw_batch.py irw_discovered.csv                # full run, resumable
    python irw_batch.py irw_discovered.csv --resume       # continue after a stop
"""

from __future__ import annotations

import datetime
import os
import re
import csv
import json
import time
import sys
import argparse
import subprocess
from collections import defaultdict
from urllib.parse import unquote, urlparse

import requests
import pandas as pd

from reserved import drop_reserved
from dryad_auth import dryad_headers, is_dryad
from irw_triage_updated import load_table, reread_hint, triage_dataset, irw_metadata, preflight_deps
from irw_discover_updated import (SourceBlocked, in_runs_dir, resolve_in_path,
                                  canonical_doi, join_queries)


class FileListUnreachable(Exception):
    """Couldn't retrieve a dataset's file listing (network/HTTP/parse error).

    Deliberately distinct from "the listing was retrieved and had no tabular
    file" -- the first is retryable and must not become a sticky verdict, the
    second is a real finding about the dataset."""

UA = {"User-Agent": "irw-batch/1.0 (research; contact itemresponsewarehouse@stanford.edu)"}
TABULAR_EXT = (".csv", ".tsv", ".tab", ".xlsx", ".xls",
               ".sav", ".dta", ".sas7bdat", ".rdata", ".rda", ".rds")
PER_DOMAIN_DELAY = 1.5          # seconds between hits to the same domain
# Dryad limits requests per hour even with a token: the 2026-12-16 pilot lost
# 66 of 204 candidates to 429 inside 12 minutes at the default pace. A longer
# gap for that one domain, and a bounded wait on 429, keep a Dryad-only pass
# inside the limit. IRW_DRYAD_DELAY overrides the gap (seconds).
DOMAIN_DELAY = {"datadryad.org": float(os.environ.get("IRW_DRYAD_DELAY", "12"))}
MAX_429_WAIT = 20 * 60          # longest single wait on a 429, seconds
CHECKPOINT = "irw_batch_checkpoint.jsonl"

# Files over this size are flagged file_too_large instead of downloaded.
# pandas readers (esp. read_stata/read_excel) can expand well beyond a
# file's on-disk size in memory -- batches 19 and 20 each OOM-killed this
# script outright (no traceback, ~21GB RSS on a 30GB box) on Dataverse
# candidates whose .dta files ran 1.4-1.58GB. See TODO.md's "no file-size
# guard" pipeline-improvement note.
MAX_FILE_BYTES = 200 * 1024 * 1024  # 200MB

# Some formats expand far more than others, so one global ceiling is not
# enough. R serialization is the worst offender: it is gzip-compressed on
# disk and pyreadr materialises the whole object, so the ratio is routinely
# 10-40x rather than the 2-4x a .dta or .xlsx costs. A 79,699,579-byte
# .RData ("Homophily in Voting Behavior", 10.5281/zenodo.7070556) SIGKILLed
# the 2026-08-28 backlog triage at row 345 of 441 with ~14GB free --
# comfortably inside the 200MB download cap, and fatal anyway. Nothing was lost only
# because the run checkpoints; an unattended batch that dies this way stops
# dead. 25MB here bounds the expanded object at roughly 1GB.
FORMAT_MAX_BYTES = {
    (".rdata", ".rda", ".rds"): 25 * 1024 * 1024,
}


def format_ceiling(filename: str) -> int:
    """The size ceiling that applies to this file, by extension."""
    name = (filename or "").lower()
    for exts, limit in FORMAT_MAX_BYTES.items():
        if name.endswith(exts):
            return limit
    return MAX_FILE_BYTES


class FileTooLarge(Exception):
    def __init__(self, size: int, limit: int = MAX_FILE_BYTES):
        self.size = size
        self.limit = limit
        super().__init__(f"{size:,} bytes, over the {limit:,}-byte ceiling")


# ---------------------------------------------------------------------------
# License checking
# ---------------------------------------------------------------------------

# Ruled 2026-10-01 (datastandard.md "Before you start"): non-commercial
# licences are hostable, with the NC carried into Derived_License, and so is
# GPL. ND forbids the reshaping IRW does, so anything with ND stays blocked.
_BLOCKED_LICENSES = {"cc-by-nd", "cc-by-nc-nd", "all-rights-reserved", "arr"}
_OPEN_LICENSES    = {"cc0", "cc-pddc", "cc-by", "cc-by-sa", "public-domain",
                     "cc-by-nc", "cc-by-nc-sa", "gpl", "gpl-2", "gpl-3"}

def _norm_license(raw: str) -> str:
    s = raw.lower().strip()
    s = re.sub(r"\s+", "-", s)
    # SPDX licence pages, which is how Dryad reports its licence
    # ("https://spdx.org/licenses/CC0-1.0.html").
    s = re.sub(r"^https?://spdx\.org/licenses/([^/]+?)(?:\.html)?/?$", r"\1", s)
    s = re.sub(r"[-_]?\d+\.\d+$", "", s)   # strip version (e.g. cc-by-4.0 -> cc-by)
    s = re.sub(r"https?://.*creativecommons\.org/licenses/([^/]+).*", r"cc-\1", s)
    s = re.sub(r"https?://.*creativecommons\.org/publicdomain/zero.*", "cc0", s)
    # Spelled-out Creative Commons names, as OSF and some Dataverse
    # installations report them ("CC-By Attribution-NonCommercial 4.0
    # International"). Without this an NC deposit normalises to a long
    # unrecognised string, which reads as unknown rather than blocked.
    if "creative-commons" in s or s.startswith("cc"):
        if "zero" in s or re.match(r"^cc-?0", s) or "public-domain-dedication" in s:
            return "cc0"
        if "attribution" in s:
            parts = ["cc", "by"]
            if "noncommercial" in s or "non-commercial" in s:
                parts.append("nc")
            if "noderiv" in s or "no-deriv" in s:
                parts.append("nd")
            if "sharealike" in s or "share-alike" in s:
                parts.append("sa")
            return "-".join(parts)
    return s

def check_license(raw: str) -> tuple[str, bool, bool]:
    """Returns (normalized, is_blocked, is_unknown)."""
    if not raw:
        return ("unknown", False, True)
    n = _norm_license(raw)
    return (n, n in _BLOCKED_LICENSES, n not in _OPEN_LICENSES and n not in _BLOCKED_LICENSES)


# ---------------------------------------------------------------------------
# RESOLVE: landing page -> direct data-file URL(s) + license
#   Each helper returns ([(file_url, filename)], license_str).
# ---------------------------------------------------------------------------

def _zenodo_files(url: str) -> tuple:
    m = re.search(r"(?:record|records)/(\d+)", url)
    if not m:
        return [], "", []
    r = requests.get(f"https://zenodo.org/api/records/{m.group(1)}",
                     headers=UA, timeout=30)
    r.raise_for_status()
    data = r.json()
    license_raw = (data.get("metadata", {}).get("license", {}) or {}).get("id", "")
    out, oversized = [], []
    for f in data.get("files", []):
        key = f.get("key", "")
        link = f.get("links", {}).get("self", "")
        if key.lower().endswith(TABULAR_EXT) and link:
            if (f.get("size") or 0) > MAX_FILE_BYTES:
                oversized.append((key, f.get("size")))
                continue
            out.append((link, key, f.get("size") or 0))
    return out, license_raw, oversized


def _datacite_license(doi: str) -> str:
    """The licence a deposit's host registered with DataCite, or ''. Best effort: a
    failed lookup leaves the licence unknown, it never fails the candidate."""
    if not doi:
        return ""
    try:
        r = requests.get(f"https://api.datacite.org/dois/{doi}", headers=UA, timeout=30)
        r.raise_for_status()
        rights = r.json()["data"]["attributes"].get("rightsList") or []
    except (requests.RequestException, KeyError, TypeError, ValueError):
        return ""
    return next((x.get("rightsIdentifier") or x.get("rights") or "" for x in rights), "")


def _figshare_files(url: str) -> tuple:
    # The article id is the LAST number, except for a trailing version
    # segment. The two-optional-segments form read the version of a legacy
    # ".../articles/<slug>/<id>/<version>" URL as the id and then asked for
    # article 1 (404 -> FileListUnreachable). Found 2026-09-16 on
    # figshare.com/articles/survey3a/7357034/1, a live CC BY deposit.
    m = re.search(r"articles/(?:[^/?#]+/)*?(\d{4,})(?:/(\d+))?/?(?:[?#]|$)", url)
    if not m:
        return [], "", []
    r = requests.get(f"https://api.figshare.com/v2/articles/{m.group(1)}",
                     headers=UA, timeout=30)
    r.raise_for_status()
    data = r.json()
    # Seen 2026-12-14: the API answers {"value": null, "name": null, "url": null} for
    # figshare.com user deposits, including old ones known to be CC BY, while figshare's
    # own DataCite record still carries the licence.
    license_raw = (data.get("license") or {}).get("name") or _datacite_license(data.get("doi", ""))
    out, oversized = [], []
    for f in data.get("files", []):
        name = f.get("name", "")
        dl = f.get("download_url", "")
        if name.lower().endswith(TABULAR_EXT) and dl:
            if (f.get("size") or 0) > MAX_FILE_BYTES:
                oversized.append((name, f.get("size")))
                continue
            out.append((dl, name, f.get("size") or 0))
    return out, license_raw, oversized


def _wait_for_domain(dom: str) -> None:
    """Sleep until DOM may be hit again (its own gap, or PER_DOMAIN_DELAY)."""
    wait = DOMAIN_DELAY.get(dom, PER_DOMAIN_DELAY) - (time.time() - _last_hit[dom])
    if wait > 0:
        time.sleep(wait)


def _retry_after(resp, attempt: int) -> float:
    """Seconds to wait after a 429: Retry-After if given, else a growing gap."""
    try:
        ra = float(getattr(resp, "headers", {}).get("Retry-After") or 0)
    except (TypeError, ValueError):
        ra = 0.0
    return min(ra or 120 * (attempt + 1), MAX_429_WAIT)


def _dryad_api_get(url: str) -> "requests.Response":
    """GET a Dryad API URL, paced with the downloads and patient on 429.

    The metadata calls count against the same hourly limit as the file
    downloads, so they share datadryad.org's gap."""
    dom = "datadryad.org"
    for attempt in range(4):
        _wait_for_domain(dom)
        r = requests.get(url, headers=dryad_headers(UA), timeout=30)
        _last_hit[dom] = time.time()
        if getattr(r, "status_code", 200) != 429 or attempt == 3:
            r.raise_for_status()
            return r
        time.sleep(_retry_after(r, attempt))
    return r


def _dryad_files(doi: str) -> tuple:
    if not doi:
        return [], "", []
    enc = requests.utils.quote(f"doi:{doi}", safe="")
    base = "https://datadryad.org/api/v2"
    r = _dryad_api_get(f"{base}/datasets/{enc}/versions")
    versions = r.json().get("_embedded", {}).get("stash:versions", [])
    if not versions:
        return [], "", []
    latest_ver = versions[-1]
    # The licence is a field of the dataset, not of its versions: reading it
    # off the version gave "" for every Dryad deposit, so each one was flagged
    # license_unknown (BATCH_LOG 2026-12-16f).
    license_raw = latest_ver.get("license", "")
    if not license_raw:
        try:
            license_raw = _dryad_api_get(f"{base}/datasets/{enc}").json().get("license") or ""
        except Exception:
            license_raw = ""
    files_link = latest_ver.get("_links", {}).get("stash:files", {}).get("href", "")
    if not files_link:
        return [], license_raw, []
    r2 = _dryad_api_get(f"https://datadryad.org{files_link}")
    out, oversized = [], []
    for f in r2.json().get("_embedded", {}).get("stash:files", []):
        name = f.get("path", "")
        dl = f.get("_links", {}).get("stash:download", {}).get("href", "")
        if name.lower().endswith(TABULAR_EXT) and dl:
            if (f.get("size") or 0) > MAX_FILE_BYTES:
                oversized.append((name, f.get("size")))
                continue
            # (dryad_auth.py, 2026-12-16: with DRYAD_TOKEN or a client
            # id/secret configured this URL is fetched with a bearer token.)
            # Dryad downloads are not reachable unauthenticated as of
            # 2026-08-26, and neither available path is usable:
            #   /api/v2/files/{id}/download  -> 401 Unauthorized
            #   /downloads/file_stream/{id}  -> HTTP 200, but the body is a
            #                                   JS bot-challenge page reading
            #                                   "Validating...", not the file
            # The API URL is kept deliberately. It fails loudly with a 401,
            # whereas the file_stream path would hand `load_table` 4KB of HTML
            # to parse as a CSV and could yield a bogus table. Same class of
            # problem as the Harvard Dataverse WAF challenge (BATCH_LOG
            # 2026-08-17); it needs credentials or a headless browser, not a
            # URL change.
            out.append((f"https://datadryad.org{dl}", name, f.get("size") or 0))
    return out, license_raw, oversized


def _dataverse_instance(url: str, doi: str) -> str:
    """Which Dataverse installation hosts this record.

    The resolver used to hardcode dataverse.harvard.edu, so every non-Harvard
    installation (SURF/DANS, Scholars Portal/Borealis, ICPSR-adjacent, ...)
    got its persistentId queried against Harvard, which answers 403. Those
    rows then surfaced as no_usable_file -- 503 of them in the 2026-08-27
    repo sweep -- against datasets no resolver had actually read.

    A landing-page URL already names the host. A bare doi.org link does not,
    so follow the redirect (HEAD, no body) to find out."""
    host = (urlparse(url).netloc or "").lower()
    if host and "doi.org" not in host and "hdl.handle.net" not in host:
        return f"https://{host}"
    target = url or (f"https://doi.org/{doi}" if doi else "")
    if target:
        try:
            resp = requests.head(target, headers=UA, timeout=30,
                                 allow_redirects=True)
            h = (urlparse(resp.url).netloc or "").lower()
            if h and "doi.org" not in h:
                return f"https://{h}"
        except Exception:
            pass
    return "https://dataverse.harvard.edu"


def _dataverse_files(url: str, doi: str) -> tuple:
    # The URL's own identifier first: `doi` is lowercased, and Telkom University's
    # installation 404s on anything but the original case. It also covers
    # installations that mint handles (BRIN: hdl:20.500.12690/...).
    m = re.search(r"persistentId=((?:doi|hdl):[^&#]+)", unquote(url))
    pid = m.group(1) if m else (f"doi:{doi}" if doi else None)
    if not pid:
        return [], "", []
    base = _dataverse_instance(url, doi)
    r = requests.get(f"{base}/api/datasets/:persistentId/",
                     params={"persistentId": pid}, headers=UA, timeout=30)
    if getattr(r, "status_code", 200) == 404 and "/file.xhtml" in url and pid.count("/") >= 2:
        # A file-level DOI (.../DATASET/FILE) has no file listing of its own;
        # its dataset, one segment up, does.
        r = requests.get(f"{base}/api/datasets/:persistentId/",
                         params={"persistentId": pid.rsplit("/", 1)[0]},
                         headers=UA, timeout=30)
    if r.headers.get("x-amzn-waf-action") == "challenge":
        raise SourceBlocked(
            f"dataverse.harvard.edu is behind an AWS WAF JS bot-challenge "
            f"(HTTP {r.status_code}, empty body) -- site-wide, not "
            "query-specific. The same block hits /api/access/datafile, so no "
            "Dataverse candidate can be triaged until it lifts.")
    r.raise_for_status()
    latest = r.json().get("data", {}).get("latestVersion", {})
    # Dataverse < 5.10 returns license as a bare string ("CC0"), newer as
    # {"name": ..., "uri": ...}. The dict-only read crashed on older
    # installations (datahub.tec.mx, PLOS 10.1371/journal.pone.0327226).
    lic = latest.get("license") or {}
    license_raw = (lic.get("name", "") if isinstance(lic, dict) else str(lic)) \
        or latest.get("termsOfUse", "")
    out, oversized = [], []
    for f in latest.get("files", []):
        df = f.get("dataFile", {})
        name = df.get("filename", "")
        fid = df.get("id")
        if name.lower().endswith(TABULAR_EXT) and fid:
            if (df.get("filesize") or 0) > MAX_FILE_BYTES:
                oversized.append((name, df.get("filesize")))
                continue
            out.append((f"{base}/api/access/datafile/{fid}", name, df.get("filesize") or 0))
    return out, license_raw, oversized


def _osf_api_get(url: str, params: dict) -> "requests.Response":
    """GET an api.osf.io endpoint, retrying the transient refusals.

    OSF answers 503 "Service Temporarily Unavailable" (and 429) under load,
    and a single attempt turns a live deposit into a sticky `download_failed`
    that reads exactly like a dead link: 10 of the 13 download_failed rows in
    the 2026-10-16 PMC monthly run were this, all of them cc-by OSF deposits
    that were never actually read.
    """
    for attempt in range(4):
        r = requests.get(url, params=params, headers=UA, timeout=30)
        # getattr: the existing test doubles are minimal response stubs.
        status = getattr(r, "status_code", 200)
        if status not in (429, 500, 502, 503, 504) or attempt == 3:
            r.raise_for_status()
            return r
        time.sleep(float(getattr(r, "headers", {}).get("Retry-After") or 0)
                   or 5 * (attempt + 1))
    r.raise_for_status()
    return r


def _osf_license(kind: str, guid: str, params: dict) -> str:
    """The licence NAME. The relationship alone gives an opaque id
    ("563c1cf88c5e4a3877f9e96a"), which no licence check can read: a CC-BY
    node and an NC one look the same, and both fall through as unknown.
    ?embed=license returns the name in the same request."""
    r = _osf_api_get(f"https://api.osf.io/v2/{kind}/{guid}/",
                     {**params, "embed": "license"})
    data = r.json().get("data", {})
    embedded = ((data.get("embeds", {}) or {}).get("license", {}) or {}).get("data", {}) or {}
    name = (embedded.get("attributes", {}) or {}).get("name", "")
    if name:
        return name
    return (data.get("relationships", {})
            .get("license", {}).get("data", {}) or {}).get("id", "")


def _osf_files(url: str) -> tuple:
    # The guid is the first path segment. Taking the last one broke on
    # "osf.io/ajkh4/?view_only=<key>" (id read as "?view_only=...") and on
    # "osf.io/ajkh4/files/". A view-only key must ride along on every API
    # call, or a private-but-shared node answers 401.
    parsed = urlparse(url)
    m = re.match(r"/([A-Za-z0-9]{5})(?:/|$)", parsed.path or "")
    if not m:
        return [], "", []
    guid = m.group(1).lower()
    params = {}
    vo = re.search(r"view_only=([A-Za-z0-9]+)", parsed.query or "")
    if vo:
        params["view_only"] = vo.group(1)

    # A guid names a project, a registration or a single file, and
    # /v2/nodes/ answers 404 for the other two ("osf.io/3h5a7" in PLOS
    # 10.1371/journal.pone.0233137 is one .xlsx). Ask what it is first.
    r = _osf_api_get(f"https://api.osf.io/v2/guids/{guid}/", params)
    data = r.json().get("data", {})
    kind = data.get("type", "")
    out, oversized = [], []
    if kind == "files":
        attrs = data.get("attributes", {})
        name, size = attrs.get("name", ""), attrs.get("size") or 0
        dl = data.get("links", {}).get("download", "")
        parent = re.search(r"/resources/([a-z0-9]{5})/",
                           data.get("links", {}).get("move", ""))
        license_raw = _osf_license("nodes", parent.group(1), params) if parent else ""
        if name.lower().endswith(TABULAR_EXT) and dl:
            if size > MAX_FILE_BYTES:
                oversized.append((name, size))
            else:
                out.append((dl, name, size))
        return out, license_raw, oversized
    if kind not in ("nodes", "registrations"):
        return [], "", []
    license_raw = _osf_license(kind, guid, params)

    # Data usually sits one or two folders down ("Data/", "Study 1/raw/");
    # reading only the storage root reported those nodes as no_usable_file.
    def walk(listing_url, depth):
        r2 = _osf_api_get(listing_url, params)
        for f in r2.json().get("data", []):
            attrs = f.get("attributes", {})
            name = attrs.get("name", "")
            if attrs.get("kind") == "folder":
                sub = ((f.get("relationships", {}).get("files", {})
                        .get("links", {}).get("related", {})) or {}).get("href", "")
                if sub and depth < 2:
                    walk(sub, depth + 1)
                continue
            dl = f.get("links", {}).get("download", "")
            if name.lower().endswith(TABULAR_EXT) and dl:
                if vo:
                    dl += ("&" if "?" in dl else "?") + f"view_only={vo.group(1)}"
                if (attrs.get("size") or 0) > MAX_FILE_BYTES:
                    oversized.append((name, attrs.get("size")))
                    continue
                out.append((dl, name, attrs.get("size") or 0))

    walk(f"https://api.osf.io/v2/{kind}/{guid}/files/osfstorage/", 0)
    return out, license_raw, oversized


def _mendeley_files(url: str) -> tuple:
    """Mendeley Data (data.mendeley.com).

    Reached almost entirely via DataCite, whose records point at the
    landing page. That page is JS-rendered, so a scraper sees no files at
    all -- which is how the 2026-08-24 weekly run retired 29 Mendeley
    deposits as no_usable_file when every one I spot-checked had a .csv,
    .xlsx or .sav sitting right there. The public API needs no key and
    returns files and licence in one call."""
    m = re.search(r"/datasets/([A-Za-z0-9]+)", url)
    if not m:
        return [], "", []
    r = requests.get(
        f"https://data.mendeley.com/public-api/datasets/{m.group(1)}",
        headers=UA, timeout=30)
    r.raise_for_status()
    data = r.json()
    lic = data.get("data_licence") or {}
    license_raw = lic.get("short_name") or lic.get("url") or ""
    out, oversized = [], []
    for f in data.get("files", []):
        name = f.get("filename", "")
        cd = f.get("content_details") or {}
        dl = cd.get("download_url", "")
        if name.lower().endswith(TABULAR_EXT) and dl:
            size = f.get("size") or cd.get("size") or 0
            if size > MAX_FILE_BYTES:
                oversized.append((name, size))
                continue
            out.append((dl, name, size))
    return out, license_raw, oversized


_PSYCHARCHIVES = "https://www.psycharchives.org"
_RE_PA_UUID   = re.compile(r"/items?/([0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-"
                           r"[0-9a-f]{4}-[0-9a-f]{12})", re.I)
_RE_PA_HANDLE = re.compile(r"(20\.500\.12034/[\w.]+)")


def _psycharchives_files(url: str, doi: str) -> tuple:
    """PsychArchives (ZPID), DSpace 6 at /rest.

    Three URL shapes reach here and all three work: the item page
    `/en/item/<uuid>` that from_psycharchives yields, a
    `hdl.handle.net/20.500.12034/<n>` handle, and -- via the caller's
    _resolve_to_landing() -- a bare 10.23668 DOI, which redirects to the
    item page.

    The licence is `dc.rights.uri`, which is a creativecommons.org URL for
    the open half of the repository and so normalises through _norm_license()
    unchanged. The other values it takes are deliberately left to read as
    unknown, which skips them: `dc.rights` of `restrictedAccess` goes with a
    Scientific Use License (a signed-agreement route, not a licence we can
    redistribute under) or with /individualterms (per-file terms, not stated
    in metadata at all).
    """
    m = _RE_PA_UUID.search(url or "")
    if m:
        endpoint = f"{_PSYCHARCHIVES}/rest/items/{m.group(1)}"
    else:
        h = _RE_PA_HANDLE.search(url or "")
        if not h:
            return [], "", []
        endpoint = f"{_PSYCHARCHIVES}/rest/handle/{h.group(1)}"
    r = requests.get(endpoint, params={"expand": "bitstreams,metadata"},
                     headers={**UA, "Accept": "application/json"}, timeout=40)
    r.raise_for_status()
    data = r.json()
    md = {}
    for entry in data.get("metadata") or []:
        md.setdefault(entry.get("key") or "", entry.get("value") or "")
    license_raw = md.get("dc.rights.uri") or md.get("dc.rights") or ""
    out, oversized = [], []
    for b in data.get("bitstreams") or []:
        name = b.get("name") or ""
        link = b.get("retrieveLink") or ""
        if not (name.lower().endswith(TABULAR_EXT) and link):
            continue
        size = b.get("sizeBytes") or 0
        if size > MAX_FILE_BYTES:
            oversized.append((name, size))
            continue
        out.append((f"{_PSYCHARCHIVES}{link}" if link.startswith("/") else link,
                    name, size))
    return out, license_raw, oversized


# Hosts we can resolve regardless of which index surfaced the candidate.
# Deliberately narrow: _dataverse_files() hardcodes the Harvard API base,
# so other Dataverse installations (entrepot.recherche.data.gouv.fr,
# data.ru.nl, ...) must NOT be routed here.
_HOST_RESOLVERS = [
    ("data.mendeley.com", lambda url, doi: _mendeley_files(url)),
    ("zenodo.org",        lambda url, doi: _zenodo_files(url)),
    ("figshare.com",      lambda url, doi: _figshare_files(url)),
    ("osf.io",            lambda url, doi: _osf_files(url)),
    ("datadryad.org",     lambda url, doi: _dryad_files(doi)),
    ("dataverse.harvard.edu", _dataverse_files),
    ("psycharchives.org", _psycharchives_files),
]


# A candidate whose `url` is a bare doi.org link reaches none of the resolvers
# above: _host_resolver() sees host `doi.org`, and the four URL-keyed helpers
# (_zenodo_files, _figshare_files, _osf_files, _mendeley_files) all pull the
# record id out of the landing URL, so they return an empty list and the row
# is retired as `no_usable_file` -- a sticky verdict against a deposit nobody
# looked at. _dryad_files and _dataverse_files work from the DOI instead,
# which is why re-mining the repos ledger in 2026-10 produced leads from
# Dataverse and nothing at all from Zenodo: all 52 Zenodo rows of the pilot
# came back `no_usable_file`, and the one I checked afterwards
# (10.5281/zenodo.14768211) has a CC BY 4.0 .xlsx sitting in it (irw#3051).
#
# Resolving the DOI to its landing page first fixes the four helpers and the
# host dispatch in one place. One extra request, only for a row that would
# otherwise have reached no resolver at all.
_RE_RECORD_ID_IN_URL = re.compile(r"(?:record|records|articles|datasets|"
                                  r"dataset\.xhtml|stash)", re.I)


def _resolve_to_landing(url: str, doi: str) -> str:
    """Follow a bare DOI to the repository landing page it points at.

    Returns `url` unchanged when it already looks like a record page, when
    there is no DOI to follow, or when the redirect cannot be read -- the
    caller's existing behaviour then applies. The redirect itself is
    _landing_url(), which the article connectors already use for the same
    reason."""
    if url and _RE_RECORD_ID_IN_URL.search(url):
        return url
    host = (urlparse(url).netloc or "").lower()
    if url and host and "doi.org" not in host and _host_resolver(url):
        return url          # a host we resolve, in a form we don't recognise
    if not doi:
        return url
    try:
        final = _landing_url(f"https://doi.org/{doi.strip()}")
    except Exception:
        return url
    return final or url


def _host_resolver(url: str):
    host = (urlparse(url).netloc or "").lower()
    for suffix, fn in _HOST_RESOLVERS:
        if host == suffix or host.endswith("." + suffix):
            return fn
    return None


# Deposits routinely ship a codebook in a tabular format beside the data, and
# the repo APIs list files alphabetically or by upload order, so callers that
# take files[0] triaged the codebook. Zenodo 5040719 (PMC 10.1038/
# s41598-022-22994-4, 2026-09-30 weekly run) lists Wave1-4_DICTIONARY.xls
# ahead of Valide_DATA_1W-4W.csv; the dictionary was melted, read as 223 x 2
# "continuous" values, and flagged human_assistance instead of a real lead.
_DOC_NAME = re.compile(
    r"dictionar|code[ _-]?book|readme|variable[ _-]?(list|desc|info)"
    r"|metadata|data[ _-]?desc",
    re.IGNORECASE)
# Deliberately narrow: "questionnaire", "key", "labels" also appear in the
# names of real response files (questionnaire_data.csv), and a false match
# only demotes a file, but it demotes the one that mattered.


def _looks_like_documentation(name: str) -> bool:
    return bool(_DOC_NAME.search(name or ""))


def resolve_data_files(row: dict) -> tuple:
    """As _resolve_data_files_any_order, with files whose names mark them as
    documentation (codebooks, dictionaries, READMEs) moved behind the data
    files. Stable: order within each group is the repo's own. Documentation
    files stay in the list -- a deposit whose only tabular file is its
    codebook should still be triaged, not reported as having none."""
    files, lic, oversized = _resolve_data_files_any_order(row)
    files = sorted(files, key=lambda f: _looks_like_documentation(f[1]))
    return files, lic, oversized


def _resolve_data_files_any_order(row: dict) -> tuple:
    """Dispatch to the right repository resolver. Returns
    ([(file_url, name, size_bytes)], license_str, [(name, size_bytes)]) -- the
    file entries carry the size the repo API reported (0 when it reports
    none), so callers can rank candidates by data volume without a second
    round of network calls. The third
    element lists tabular files that were skipped for exceeding
    MAX_FILE_BYTES, so callers can flag them distinctly from
    'no_usable_file'."""
    src = (row.get("source") or "").lower()
    url = row.get("url") or ""
    doi = row.get("doi") or ""
    url = _resolve_to_landing(url, doi)
    try:
        # Host first, source second. `source` records which index surfaced
        # the candidate, not where the data lives, so dispatching on it
        # alone silently retired every datacite row -- 87 of the 91
        # candidates in the 2026-08-24 weekly run -- as no_usable_file
        # without any resolver ever being called. Most of those rows point
        # at hosts already handled below.
        by_host = _host_resolver(url)
        if by_host is not None:
            return by_host(url, doi)
        if src == "zenodo":
            return _zenodo_files(url)
        if src == "figshare":
            return _figshare_files(url)
        if src == "dryad":
            return _dryad_files(doi)
        if src in ("dataverse", "surf", "scholars_portal"):
            # SURF/DANS and Scholars Portal/Borealis are Dataverse
            # installations; without these names they matched no branch at
            # all and fell through to the empty-list return below.
            return _dataverse_files(url, doi)
        if re.search(r"persistentId=(?:doi|hdl):", unquote(url)):
            # Any Dataverse installation, whatever index surfaced it. DataCite
            # rows carry ".../citation?persistentId=doi:..." and matched no
            # branch here, so 135 of the 207 rows of the 2026-12-26 pt/id
            # sweep (Unicamp, SciELO Data, Fiocruz, Telkom, ...) were retired
            # as no_usable_file unopened.
            return _dataverse_files(url, doi)
        if src == "osf":
            return _osf_files(url)
        if src == "psycharchives":
            return _psycharchives_files(url, doi)
    except SourceBlocked:
        raise
    except Exception as e:
        # Distinguish "we could not reach the listing" from "we read the
        # listing and it holds nothing tabular". Both used to return an empty
        # file list, which process_one reported as no_usable_file -- a sticky
        # verdict recorded against a dataset nobody ever actually looked at.
        # Harvard's WAF made this concrete: every blocked Dataverse candidate
        # was being retired as "no resolvable tabular file on landing page".
        raise FileListUnreachable(f"{type(e).__name__}: {str(e)[:150]}") from e

    # Last resort: an institution's own figshare-powered portal
    # (repository.uj.ac.za, and the 10.25415 / 10.48422 / ... DOI prefixes)
    # is not a host we list, but its article ids are served by the central
    # figshare API all the same -- checked on repository.uj.ac.za article
    # 33093377, a CC BY 4.0 deposit the ledger had retired as
    # no_usable_file. Only reached once host and source dispatch have both
    # missed, and only for a URL shaped like a figshare article.
    #
    # This guard must accept a trailing version segment, or it rejects the
    # very URLs _figshare_files was taught to read. That function's own
    # pattern gained the `(?:/(\d+))?` group on 2026-09-16; this copy did
    # not, so ".../articles/dataset/<title>/30234109/1" -- the shape every
    # institutional portal serves (orda.shef.ac.uk, figshare.manchester.ac.uk,
    # drum.um.edu.mt, 10.15131 / 10.48420 / 10.60809 and the rest) -- never
    # reached the resolver and came back "no resolvable tabular file on
    # landing page". The one URL the 2026-10-18b fallthrough was checked
    # against, repository.uj.ac.za/articles/dataset/foo/33093377, happens to
    # carry no version segment, which is why the gap survived its test.
    # Keep the two patterns identical.
    if re.search(r"articles/(?:[^/?#]+/)*?\d{4,}(?:/\d+)?/?(?:[?#]|$)", url):
        try:
            return _figshare_files(url)
        except Exception as e:
            raise FileListUnreachable(f"{type(e).__name__}: {str(e)[:150]}") from e
    return [], "", []


# ---------------------------------------------------------------------------
# Data Availability links
#   Shared by the article connectors (irw_discover_plos.py,
#   irw_discover_pmc.py): both read a statement off an article, find the
#   deposit it names, and hand it to the resolvers above. Kept here rather
#   than in either connector -- both already import from this module, and a
#   connector importing another connector would couple two scheduled runners
#   through one's module-level constants.
# ---------------------------------------------------------------------------

_RE_URL = re.compile(r'https?://[^\s"\'<>]+')
_RE_BARE_DOI = re.compile(r'\b10\.\d{4,9}/[^\s,;)"\'<>]+')

# External repos with a resolver above. A statement naming one of these, or
# any DOI, is worth following.
_KNOWN_REPO_HOSTS = ("datadryad.org", "zenodo.org", "osf.io", "figshare.com",
                     "dataverse.harvard.edu", "data.mendeley.com")

# Sentence punctuation the scrape carries off the page: a statement reads
# "... available from https://doi.org/10.5061/dryad.j6g1c." and the trailing
# period lands inside the URL, which then 404s at the resolver. 13 of the 33
# doi.org links in the 2026-09-15 backlog re-triage carried one; 10 resolve
# once it is removed. A closing bracket is the same story ("(doi:10.18170/
# DVN/WBO7LK)"). Kept deliberately narrow: characters that are legal inside a
# DOI suffix but never end one.
_RE_TRAILING_PUNCT = re.compile(r"""[.,;:)\]}>'"]+$""")


# A statement written in Markdown ("[10.5281/zenodo.17423755](https://...)")
# leaves the encoded bracket inside the scraped URL, which then resolves to
# nothing. Seen in PMC 10.1186/s12889-018-5219-x's statement, 2026-09-16.
_RE_BRACKET_JUNK = re.compile(r"%5B|%5D|\]\(|\[", re.IGNORECASE)


def strip_trailing_punctuation(url: str) -> str:
    url = _RE_BRACKET_JUNK.split(url.strip(), 1)[0]
    return _RE_TRAILING_PUNCT.sub("", url)

def _landing_url(link: str) -> str:
    """Where a doi.org / hdl.handle.net link lands. Resolvers dispatch on the
    host, and a DOI link names no host."""
    link = strip_trailing_punctuation(link)
    host = (urlparse(link).netloc or "").lower()
    if "doi.org" not in host and "hdl.handle.net" not in host:
        return link
    resp = requests.head(link, headers=UA, timeout=30, allow_redirects=True)
    return resp.url


def _is_dataverse_host(landing: str) -> bool:
    """Does this host run Dataverse? Its version endpoint answers
    {"status":"OK","data":{"version":...}} and nothing else does."""
    parsed = urlparse(landing)
    if not parsed.netloc:
        return False
    try:
        r = requests.get(f"{parsed.scheme or 'https'}://{parsed.netloc}/api/info/version",
                         headers=UA, timeout=15)
        return bool(r.ok and (r.json().get("data") or {}).get("version"))
    except Exception:
        return False


def triage_external_link(ext_link: str, base: dict) -> dict:
    """Triage the deposit a Data Availability statement points at.

    Until 2026-09-15 this connector recorded the link and flagged the row
    no_usable_file without opening it. In that day's weekly run all 4
    spot-checked links (figshare 5544883 and 31933275, OSF J45TH and U5XKW)
    held the data, and the seen-DOI ledger retired every one. The repo
    pipeline's resolvers already read these hosts, so reuse them.

    The deposit's own licence is the one checked: the article's CC BY does
    not cover a separately deposited file.
    """
    empty = {"n_responses": "", "n_participants": "", "n_items": "",
             "density": "", "data_file": ""}
    try:
        landing = _landing_url(ext_link)
    except Exception as e:
        return {**base, **empty, "flag": "download_failed",
                "reasons": f"could not resolve Data Availability link {ext_link}: "
                           f"{type(e).__name__}"[:200]}

    doi_m = _RE_BARE_DOI.search(ext_link) or _RE_BARE_DOI.search(landing)
    doi = doi_m.group(0) if doi_m else ""
    # Any Dataverse installation, not only Harvard's: _dataverse_files()
    # finds the instance from the landing URL.
    source = "dataverse" if "/dataset.xhtml" in landing and doi else ""
    if not source and doi and _host_resolver(landing) is None:
        # /dataset.xhtml is the classic Dataverse landing path; newer installs
        # serve /collections/... instead, so ask the host what it runs rather
        # than guessing from the URL. One cheap GET, and only on a link that
        # would otherwise be discarded unopened.
        source = "dataverse" if _is_dataverse_host(landing) else ""
    if _host_resolver(landing) is None and not source:
        return {**base, **empty, "flag": "external_unresolved",
                "reasons": "no tabular-format Supporting Information file; data "
                           f"link on a host with no resolver: {landing}"[:400]}

    already = _deposit_already_in_irw(landing, doi)
    if already:
        return {**base, **empty, "flag": "already_in_irw",
                "reasons": f"the deposit this article points at ({already}) is "
                           f"already in the IRW dictionary, under another paper; "
                           f"not re-triaged: {landing}"[:400]}

    row = process_one({"source": source, "url": landing, "doi": doi})
    reasons = f"via Data Availability link {landing} | {row.get('reasons', '')}"
    return {**base, **{k: v for k, v in row.items()
                       if k not in ("source", "title", "url", "doi")},
            "reasons": reasons[:400]}



_IRW_DEPOSIT_DOIS = None


def _deposit_already_in_irw(landing: str, doi: str) -> str:
    """The IRW table name is not knowable here, but "is this deposit already
    in the dictionary" is -- and that is the question the connectors never
    asked.

    Candidate exclusion matches the *paper* DOI, which cannot catch a deposit
    that entered IRW through a different paper. One deposit routinely serves
    two: Mendeley 48y8tkf5wh is `floreskanter_2021_cerq` in the corpus and was
    re-used by PLOS 10.1371/journal.pone.0326319 in 2025, so the 2025 article
    looked new and its data was already there, byte for byte. Article-attached
    Supporting Information could not collide this way; a Data Availability
    link can, which is why this check arrives with that feature rather than
    before it. Three of five hand-picked leads on 2026-09-16 were duplicates
    of this kind.

    Returns the matched deposit DOI, or "".
    """
    global _IRW_DEPOSIT_DOIS
    if _IRW_DEPOSIT_DOIS is None:
        from irw_discover_updated import _load_existing_irw_dois
        try:
            # The dictionary's "URL (for data)" column, normalised to deposit
            # DOIs by the same extractor used here -- so the two sides of this
            # comparison are built the same way.
            _IRW_DEPOSIT_DOIS = _load_existing_irw_dois()
        except Exception:
            _IRW_DEPOSIT_DOIS = set()   # never block a run on the sheet
    if not _IRW_DEPOSIT_DOIS:
        return ""
    from irw_discover_updated import _extract_doi_from_url, norm_doi
    keys = {_extract_doi_from_url(landing) or "",
            norm_doi(doi) if doi else "",
            _extract_doi_from_url(f"https://doi.org/{doi}") if doi else ""}
    for k in keys:
        if k and k in _IRW_DEPOSIT_DOIS:
            return k
    return ""


def extract_external_link(text: str) -> str:
    """The first repository or DOI link in a Data Availability statement.

    Takes plain text, so each connector can extract the statement in its own
    format (PLOS scrapes HTML, PMC reads JATS XML) and share this.
    """
    for m in _RE_URL.finditer(text or ""):
        try:
            host = urlparse(m.group(0)).netloc
        except ValueError:
            # A '[' inside the match ("[https://osf.io/abcde]", a bracketed
            # citation run together with a link) makes urlparse raise
            # "Invalid IPv6 URL", which process_one records as flag `error`
            # -- it cost s41598-026-42435-w in the 2026-10-16 PMC monthly
            # run. A link we cannot parse is simply not the link.
            continue
        if any(h in host for h in _KNOWN_REPO_HOSTS) or "doi.org" in host:
            return strip_trailing_punctuation(m.group(0))
    # Statements often give a bare DOI ("doi: 10.5061/dryad.xxxx") with no
    # URL scheme at all.
    m = _RE_BARE_DOI.search(text or "")
    return f"https://doi.org/{strip_trailing_punctuation(m.group(0))}" if m else ""


# ---------------------------------------------------------------------------
# Politeness: per-domain rate limiting
# ---------------------------------------------------------------------------

_last_hit = defaultdict(float)

def polite_get(url: str, max_bytes: int = MAX_FILE_BYTES) -> requests.Response:
    """GET with per-domain rate limiting and a streaming size ceiling.
    Raises FileTooLarge (before the full body is buffered) if the response
    is bigger than max_bytes -- a backstop for downloads where a repo API
    doesn't expose file size upfront (e.g. PLOS supplementary files),
    complementing the pre-download size checks in the repo resolvers
    above.

    Retries a transient connection error (seen repeatedly in practice --
    brief local dropouts causing DNS-resolution failures or
    connection-refused) a couple of times with backoff before giving up,
    so a several-second blip doesn't get recorded as a permanent
    download_failed."""
    dom = urlparse(url).netloc
    for attempt in range(3):
        _wait_for_domain(dom)
        try:
            hdrs = dryad_headers(UA) if is_dryad(url) else UA
            resp = requests.get(url, headers=hdrs, timeout=120, stream=True)
            _last_hit[dom] = time.time()
            # A 429 from Dryad is the hourly limit, not a dead link: wait and
            # try again instead of recording download_failed.
            if (attempt < 2 and is_dryad(url)
                    and getattr(resp, "status_code", 200) == 429):
                time.sleep(_retry_after(resp, attempt))
                continue
            resp.raise_for_status()
            break
        except (requests.exceptions.ConnectionError,
                requests.exceptions.Timeout):
            _last_hit[dom] = time.time()
            if attempt == 2:
                raise
            time.sleep(5 * (attempt + 1))
    cl = resp.headers.get("Content-Length")
    if cl and int(cl) > max_bytes:
        resp.close()
        raise FileTooLarge(int(cl), max_bytes)
    chunks, total = [], 0
    for chunk in resp.iter_content(chunk_size=1 << 20):
        total += len(chunk)
        if total > max_bytes:
            resp.close()
            raise FileTooLarge(total, max_bytes)
        chunks.append(chunk)
    resp._content = b"".join(chunks)
    resp._content_consumed = True
    return resp


# ---------------------------------------------------------------------------
# Process one candidate
# ---------------------------------------------------------------------------

def process_one(row: dict) -> dict:
    base = {"source": row.get("source", ""), "title": row.get("title", ""),
            "url": row.get("url", ""), "doi": row.get("doi", "")}

    try:
        files, license_raw, oversized = resolve_data_files(row)
    except (SourceBlocked, FileListUnreachable) as e:
        # Retryable, so it must land on a TRANSIENT_FLAGS flag -- never on a
        # sticky verdict that would retire the candidate for good.
        return {**base, "flag": "download_failed",
                "reasons": f"could not retrieve file listing -- {e}"[:200],
                "n_responses": "", "n_participants": "", "n_items": "",
                "density": "", "data_file": ""}
    license_norm, blocked, unknown = check_license(license_raw)
    base["license"] = license_norm

    if blocked:
        return {**base, "flag": "license_restricted",
                "reasons": f"license '{license_norm}' does not permit redistribution",
                "n_responses": "", "n_participants": "", "n_items": "",
                "density": "", "data_file": ""}

    if not files:
        if oversized:
            names = "; ".join(f"{n} ({s:,} bytes)" for n, s in oversized)
            return {**base, "flag": "file_too_large",
                    "reasons": f"tabular file(s) exceed the {MAX_FILE_BYTES:,}-byte "
                               f"ceiling, not downloaded: {names}",
                    "n_responses": "", "n_participants": "", "n_items": "",
                    "density": "", "data_file": oversized[0][0]}
        return {**base, "flag": "no_usable_file",
                "reasons": "no resolvable tabular file on landing page "
                           f"(checked {', '.join(TABULAR_EXT)})",
                "n_responses": "", "n_participants": "", "n_items": "",
                "density": "", "data_file": ""}

    # Use the first tabular file. (Multi-file datasets -> human territory.)
    file_url, fname = files[0][0], files[0][1]
    # Formats that expand hard in memory get a tighter ceiling than the
    # download cap, checked BEFORE the download so an oversized .RData costs
    # nothing and, more importantly, cannot OOM-kill an unattended batch.
    declared = files[0][2] if len(files[0]) > 2 else 0
    ceiling = format_ceiling(fname)
    if ceiling < MAX_FILE_BYTES and declared > ceiling:
        return {**base, "flag": "file_too_large",
                "reasons": f"{fname}: {declared:,} bytes exceeds the "
                           f"{ceiling:,}-byte ceiling for this format, which "
                           "expands 10-40x in memory; not downloaded",
                "n_responses": "", "n_participants": "", "n_items": "",
                "density": "", "data_file": fname}
    try:
        content = polite_get(file_url).content
        # The repo API does not always report a size; re-check once the bytes
        # are in hand, before handing them to a reader that would expand them.
        if ceiling < MAX_FILE_BYTES and len(content) > ceiling:
            raise FileTooLarge(len(content), ceiling)
        df = load_table(content, filename=fname)
    except FileTooLarge as e:
        return {**base, "flag": "file_too_large", "reasons": str(e),
                "n_responses": "", "n_participants": "", "n_items": "",
                "density": "", "data_file": fname}
    except Exception as e:
        return {**base, "flag": "download_failed", "reasons": str(e)[:200],
                "n_responses": "", "n_participants": "", "n_items": "",
                "density": "", "data_file": fname}

    try:
        t = triage_dataset(df)
        meta = t.metadata or {}
        reasons = list(t.reasons)
        # First, so the 400-char cap on `reasons` cannot cut it (#2221).
        hint = reread_hint(content, fname, t)
        if hint:
            reasons.insert(0, hint)
        if unknown:
            reasons.append(f"license_unknown* — license '{license_norm}' not recognised as open; verify before submission")
        return {**base, "flag": t.flag,
                "reasons": " | ".join(reasons)[:400],
                "n_responses": meta.get("n_responses", ""),
                "n_participants": meta.get("n_participants", ""),
                "n_items": meta.get("n_items", ""),
                "density": meta.get("density", ""),
                "data_file": fname,
                "n_other_files": len(files) - 1}
    except Exception as e:
        return {**base, "flag": "error", "reasons": str(e)[:200],
                "n_responses": "", "n_participants": "", "n_items": "",
                "density": "", "data_file": fname}


# ---------------------------------------------------------------------------
# Checkpointing for resumability
# ---------------------------------------------------------------------------

def _key(row: dict) -> str:
    doi = row.get("doi")
    if doi:
        return canonical_doi(doi)
    return row.get("url") or row.get("title", "")

# Permanent, cross-run record of every candidate key (doi/url/title, same
# as _key()) this script has ever triaged -- distinct from CHECKPOINT,
# which is scoped to a single (possibly interrupted) run and, without
# --resume, gets wiped on every fresh invocation. Shared by every manual
# `python irw_batch_updated.py ...` call and by the scheduled monthly/
# weekly repos routine alike, so a candidate one already triaged doesn't
# get re-downloaded by the other. Mirrors irw_discover_plos.py's/
# irw_discover_pmc.py's SEEN_DOIS_PATH design.
SEEN_KEYS_PATH = "repo_triage_seen_keys.csv"


def _seen_key_norm(key: str) -> str:
    """The ledger's own key rule: canonicalise a DOI, pass a url/title through.

    Same expression load_seen_keys() applies on read -- the ledger predates
    canonical_doi() and still holds raw per-version keys, so Step 2b's
    write-back has to match on the canonical form too."""
    return canonical_doi(key) if "/" in (key or "") else (key or "")


def load_seen_keys(path: str = SEEN_KEYS_PATH) -> set:
    if not os.path.exists(path):
        return set()
    with open(path, newline="", encoding="utf-8") as f:
        # Canonicalise on load as well as on write: the ledger predates
        # canonical_doi() and still holds raw per-version keys, which would
        # otherwise stop matching once _key() started collapsing them.
        return {canonical_doi(row["key"]) if "/" in row["key"] else row["key"]
                for row in csv.DictReader(f) if row.get("key")}


def append_seen_keys(keys, path: str = SEEN_KEYS_PATH) -> None:
    """`keys`: each a key or a (key, flag) pair. The flag makes the exclusion
    reversible -- see seen_ledger.py (irw#2222)."""
    from seen_ledger import append_seen
    append_seen(path, "key", keys)


# Which search term(s) got each ledger key triaged (irw#4100), so terms can be
# compared by what they yield. Append-only, and a file of its own rather than a
# ledger column: adding a column rewrites every old ledger row, which the
# reserved-guard check then reads as newly added lines.
KEY_QUERIES_PATH = "repo_triage_key_queries.csv"


def append_key_queries(pairs, path: str = KEY_QUERIES_PATH) -> None:
    """`pairs`: (key, query). A key with no known query is not written."""
    pairs = [(k, q) for k, q in pairs if q]
    if not pairs:
        return
    today = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%d")
    new_file = not os.path.exists(path)
    with open(path, "a", newline="", encoding="utf-8") as f:
        w = csv.writer(f, lineterminator="\n")
        if new_file:
            w.writerow(["key", "date", "query"])
        w.writerows((k, today, q) for k, q in pairs)


def load_done(path: str) -> dict:
    done = {}
    if os.path.exists(path):
        with open(path, encoding="utf-8") as f:
            for line in f:
                try:
                    rec = json.loads(line)
                    done[rec["_key"]] = rec
                except Exception:
                    pass
    return done

def append_checkpoint(path: str, key: str, result: dict):
    with open(path, "a", encoding="utf-8") as f:
        f.write(json.dumps({"_key": key, **result}) + "\n")


# ---------------------------------------------------------------------------
# Batch driver
# ---------------------------------------------------------------------------

FLAG_ORDER = ["good", "human_assistance", "not_item_response", "below_min_n",
              "no_usable_file", "file_too_large", "license_restricted",
              "download_failed", "error"]

# Flags that mean "we couldn't reach the data", not "we evaluated the data".
# These must NEVER enter the seen-keys ledger: a source outage would otherwise
# permanently retire every candidate it touched, including after the outage
# clears. Concretely, Harvard's 2026-08-17 WAF block makes _dataverse_files()
# fail on an empty body -> download_failed; without this guard the next run
# would filter those DOIs out forever and the block would quietly cost us the
# candidates rather than just delaying them. Everything else is a real verdict
# about the dataset and stays sticky. See BATCH_LOG.md 2026-08-17.
TRANSIENT_FLAGS = {"download_failed", "error"}

OVERSIZED_PATH = "oversized_candidates.csv"


def append_oversized(rows) -> None:
    """Record file_too_large candidates so a sticky verdict does not lose them."""
    rows = [r for r in rows]
    if not rows:
        return
    cols = ["date_added", "source", "title", "url", "doi", "license",
            "data_file", "reasons"]
    today = datetime.date.today().isoformat()
    existing = set()
    if os.path.exists(OVERSIZED_PATH):
        with open(OVERSIZED_PATH, newline="", encoding="utf-8") as fh:
            existing = {r.get("doi") or r.get("url")
                        for r in csv.DictReader(fh)}
    new = [r for r in rows if (r.get("doi") or r.get("url")) not in existing]
    if not new:
        return
    write_header = not os.path.exists(OVERSIZED_PATH)
    with open(OVERSIZED_PATH, "a", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=cols, extrasaction="ignore")
        if write_header:
            w.writeheader()
        for r in new:
            w.writerow({**{c: r.get(c, "") for c in cols},
                        "date_added": today})
    print(f"{len(new)} oversized candidate(s) recorded in {OVERSIZED_PATH}",
          flush=True)


# Candidates found but not yet triaged, carried between runs (irw#3388, ruled
# 2026-11-04 option b). A capped run (--limit) used to drop everything past the
# cap: the candidate CSV lives in the gitignored runs/ directory and dies with
# the cloud container, while each search term's watermark has already moved to
# the run date, so the remainder never came back. With --backlog the run
# triages these rows first and writes back what is still owed:
#   * rows the cap did not reach, unchanged;
#   * download_failed / error rows, with `attempts` + 1 -- they are kept out of
#     the ledger so they can be retried, and this file is now where the retry
#     comes from. After BACKLOG_MAX_ATTEMPTS they are dropped and listed.
# A row already in the seen-keys ledger is dropped on read. An option, not the
# default: the PLOS, PMC and one-off runs share this script.
BACKLOG_EXTRA = ["first_seen", "attempts"]
BACKLOG_MAX_ATTEMPTS = 3


def load_backlog(path: str) -> tuple[list[dict], list[str]]:
    if not os.path.exists(path):
        return [], []
    with open(path, newline="", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        return drop_reserved(reader), list(reader.fieldnames or [])


def write_backlog(path: str, rows: list[dict], fieldnames: list[str]) -> None:
    cols = [c for c in fieldnames if c not in BACKLOG_EXTRA] + BACKLOG_EXTRA
    tmp = path + ".tmp"
    with open(tmp, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=cols, extrasaction="ignore", lineterminator="\n")
        w.writeheader()
        for r in drop_reserved(rows):
            w.writerow({c: r.get(c, "") for c in cols})
    os.replace(tmp, path)


def _merge_repeats(rows: list[dict]) -> list[dict]:
    """One row per key, in first-seen order, `query` naming every term that
    returned it. The monthly sweep writes a deposit once per term, and each
    copy used to be downloaded and triaged again (irw#4100)."""
    out, by_key = [], {}
    for r in rows:
        k = _key(r)
        if k and k in by_key:
            first = by_key[k]
            if r.get("query"):
                first["query"] = join_queries(first.get("query"), r["query"])
            continue
        r = dict(r)
        if k:
            by_key[k] = r
        out.append(r)
    return out


def _merge_backlog(backlog_rows: list[dict], new_rows: list[dict], today: str) -> list[dict]:
    """Backlog first, then new candidates; one row per key, the backlog's copy winning
    (it carries first_seen and attempts)."""
    return _merge_repeats(
        backlog_rows + [{**r, "first_seen": r.get("first_seen") or today,
                         "attempts": r.get("attempts") or "0"} for r in new_rows])


def run_batch(candidates_csv: str, out_csv: str, limit: int | None,
              resume: bool, checkpoint: str = CHECKPOINT,
              ignore_seen_keys: bool = False,
              backlog: str | None = None) -> pd.DataFrame:
    with open(candidates_csv, newline="", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        # Reserved sources leave here, before any ledger, backlog, checkpoint
        # or human_review output can see them (reserved.py).
        rows = drop_reserved(reader)
        fieldnames = list(reader.fieldnames or [])
    rows = _merge_repeats(rows)

    if backlog:
        backlog_rows, backlog_cols = load_backlog(backlog)
        fieldnames += [c for c in backlog_cols if c not in fieldnames]
        rows = _merge_backlog(backlog_rows, rows, datetime.date.today().isoformat())
        print(f"Backlog {backlog}: {len(backlog_rows):,} row(s) triaged first", flush=True)

    global_seen = set() if ignore_seen_keys else load_seen_keys()
    if global_seen:
        print(f"Excluding {len(global_seen):,} candidates already triaged in a prior "
              f"run (manual or scheduled -- see {SEEN_KEYS_PATH})")
        rows = [r for r in rows if _key(r) not in global_seen]

    leftover = []
    if limit:
        rows, leftover = rows[:limit], rows[limit:]

    has_query = "query" in fieldnames   # a hand-made candidates file may not

    done = load_done(checkpoint) if resume else {}
    if resume and done:
        print(f"Resuming — {len(done)} already done, will be skipped.")
    elif not resume and os.path.exists(checkpoint):
        os.remove(checkpoint)   # fresh run

    results = list(done.values())
    by_key = dict(done)
    newly_seen = []
    key_queries = []
    n_retryable = 0
    blocked_srcs: dict[str, str] = {}   # source -> why, once it hard-blocks
    for i, row in enumerate(rows, 1):
        k = _key(row)
        query = row.get("query") or ""
        if k in done:
            if has_query:      # a checkpoint from before the column lacks it
                done[k]["query"] = join_queries(done[k].get("query"), query)
            # A --resume skips rows the interrupted run already triaged, but
            # that run never reached append_seen_keys() below, so their
            # verdicts must be carried into the ledger here or they are lost
            # (the 2026-11-20 sweep's pause/resume left 297 of 503 keys out).
            if done[k].get("flag") not in TRANSIENT_FLAGS:
                newly_seen.append((k, done[k].get("flag")))
                key_queries.append((k, query))
            continue
        src = (row.get("source") or "").lower()
        if src in blocked_srcs:
            # Already known unreachable this run -- don't spend a doomed
            # request per row. Still recorded (retryably) so the candidate
            # shows up in the output and comes back on the next run.
            res = {**{"source": row.get("source", ""), "title": row.get("title", ""),
                      "url": row.get("url", ""), "doi": row.get("doi", ""),
                      "license": ""},
                   "flag": "download_failed",
                   "reasons": f"skipped -- {src} blocked earlier this run: "
                              f"{blocked_srcs[src]}"[:200],
                   "n_responses": "", "n_participants": "", "n_items": "",
                   "density": "", "data_file": ""}
            if has_query:
                res["query"] = query
            append_checkpoint(checkpoint, k, res)
            results.append(res)
            by_key[k] = res
            n_retryable += 1
            continue
        print(f"[{i}/{len(rows)}] {row.get('source',''):9} "
              f"{(row.get('title','') or '')[:55]}", flush=True)
        res = process_one(row)
        if has_query:
            res["query"] = query
        if res.get("flag") == "download_failed" and "WAF" in res.get("reasons", ""):
            blocked_srcs[src] = "AWS WAF bot-challenge"
            print(f"        !! {src} appears blocked -- skipping its remaining "
                  f"rows this run (they stay retryable)", flush=True)
        append_checkpoint(checkpoint, k, res)
        results.append(res)
        by_key[k] = res
        if res.get("flag") not in TRANSIENT_FLAGS:
            newly_seen.append((k, res.get("flag")))
            key_queries.append((k, query))
        else:
            n_retryable += 1
        print(f"        -> {res['flag']}", flush=True)

    if n_retryable:
        print(f"\n{n_retryable} candidate(s) left OUT of {SEEN_KEYS_PATH} "
              f"({'/'.join(sorted(TRANSIENT_FLAGS))}) so a later run retries "
              f"them once the source is reachable again", flush=True)

    # file_too_large is a sticky verdict, so these candidates never surface in
    # a later run's output -- but they are real datasets a person can still
    # process by hand, and the format ceilings deliberately reject files a
    # bigger machine could read. Park them somewhere visible instead of
    # letting the ledger swallow them silently.
    append_oversized(r for r in results if r.get("flag") == "file_too_large")

    if not ignore_seen_keys:
        append_seen_keys(newly_seen)
        append_key_queries(key_queries)

    if backlog:
        owed, retired = [], []
        for row in rows:
            res = by_key.get(_key(row))
            if res is None:            # not reached (a crash mid-run): still owed
                owed.append(row)
            elif res.get("flag") in TRANSIENT_FLAGS:
                # a row skipped because its source was blocked was never tried
                tried = not str(res.get("reasons", "")).startswith("skipped --")
                n = int(row.get("attempts") or 0) + (1 if tried else 0)
                (retired if n >= BACKLOG_MAX_ATTEMPTS else owed).append({**row, "attempts": str(n)})
        owed += leftover
        write_backlog(backlog, owed, fieldnames)
        print(f"Backlog {backlog}: {len(owed):,} row(s) still owed "
              f"({len(leftover):,} past the cap, {len(owed) - len(leftover):,} to retry)",
              flush=True)
        for r in retired:
            print(f"        dropped after {BACKLOG_MAX_ATTEMPTS} failed attempts: "
                  f"{r.get('source', '')} {_key(r)}", flush=True)

    df = pd.DataFrame(results)
    if not df.empty:
        df["_o"] = df["flag"].apply(lambda f: FLAG_ORDER.index(f)
                                    if f in FLAG_ORDER else 99)
        df = df.sort_values(["_o", "density"], ascending=[True, False]).drop(columns="_o")
        df.to_csv(out_csv, index=False)
    return df


def main():
    preflight_deps()
    ap = argparse.ArgumentParser()
    ap.add_argument("candidates_csv")
    ap.add_argument("--out", default="irw_triage.csv")
    ap.add_argument("--limit", type=int, default=None,
                    help="process only the first N (use this to test first!)")
    ap.add_argument("--resume", action="store_true",
                    help="skip rows already in the checkpoint")
    ap.add_argument("--ignore-seen-keys", action="store_true",
                    help=f"don't consult/update {SEEN_KEYS_PATH} (the cross-run dedup "
                         "store shared with the scheduled repos routine) -- use to "
                         "deliberately re-triage a candidate, e.g. after a script fix")
    ap.add_argument("--backlog", default=None,
                    help="tracked CSV of candidates still owed a triage (irw#3388): "
                         "triaged before CANDIDATES_CSV, and rewritten with whatever "
                         "the --limit cap left plus download_failed/error rows to "
                         f"retry (dropped after {BACKLOG_MAX_ATTEMPTS} attempts). The "
                         "repos routine passes repo_triage_backlog.csv")
    ap.add_argument("--retriage", action="store_true",
                    help="on finishing, run irw_retriage_ha.py over this run's "
                         "human_assistance rows (Step 2b) and write "
                         "<out>.retriage_ha.csv. Scheduled/unattended runs should "
                         "always pass this -- see the note in main()")
    args = ap.parse_args()

    args.candidates_csv = resolve_in_path(args.candidates_csv)
    args.out = in_runs_dir(args.out)
    # Derive the checkpoint from the output name. It used to be one fixed
    # top-level file for every run, and a non-resume run deletes it on start --
    # so two triage runs going at once silently wiped each other's progress and
    # a --resume afterwards resumed against the wrong run's rows.
    args.checkpoint = os.path.splitext(args.out)[0] + ".checkpoint.jsonl"
    df = run_batch(args.candidates_csv, args.out, args.limit, args.resume,
                   checkpoint=args.checkpoint,
                   ignore_seen_keys=args.ignore_seen_keys,
                   backlog=args.backlog)
    print("\n" + "=" * 50)
    if df.empty:
        print("No results.")
        return
    counts = df["flag"].value_counts()
    print("TRIAGE SUMMARY")
    for flag in FLAG_ORDER:
        if flag in counts:
            print(f"  {flag:18} {counts[flag]}")
    print(f"\nFull summary -> {args.out}")
    print("Work the 'good' rows first; they're sorted to the top.")
    # The queue sheet and irw_process_queue.py were retired (2026-06-24 /
    # 2026-08-12); pointing people at them was sending them to a dead end.
    print("Write a per-dataset script in data/ for good / worth_retrying.")

    # Step 2b, chained rather than suggested. This used to be a one-line
    # print telling the reader to "refine the human_assistance rows with
    # irw_retriage_ha.py" -- and the scheduled routines simply didn't, run
    # after run, committing triage CSVs with no refined_flag column and
    # leaving the whole bucket unclassified (2026-09-07 is one of several).
    # A hint that is ignored every week is not a hint that needs rewording,
    # it needs to stop being optional.
    #
    # The implementation lives in irw_retriage_ha.chain_step2b so the three
    # scheduled connectors, which never call this script, get the same step
    # rather than a second copy that drifts (see that docstring).
    from irw_retriage_ha import chain_step2b
    chain_step2b(args.out, run=args.retriage,
                 ledger=SEEN_KEYS_PATH, key_field="key",
                 update_ledger=not args.ignore_seen_keys)


if __name__ == "__main__":
    main()
