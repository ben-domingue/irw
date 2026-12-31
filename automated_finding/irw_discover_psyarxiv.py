"""New PsyArXiv preprints -> candidate datasets.

PsyArXiv left OSF in early December 2026: api.osf.io lists no PsyArXiv preprint
posted after 2026-12-03. This reads PsyArXiv's own API (docs:
https://www.psyarxiv.org/api), which needs no key and gives each preprint's
declared data links.

    python irw_discover_psyarxiv.py fetch  [--days 7 | --from D --to D | --pending]
    python irw_discover_psyarxiv.py triage [--max-minutes 40]
    python irw_discover_psyarxiv.py verdicts runs/psyarxiv/verdicts.txt
    python irw_discover_psyarxiv.py build

fetch     lists preprints posted in the window, drops those already seen, and
          writes runs/psyarxiv/papers.jsonl plus abstracts*.txt to read.
triage    opens each declared deposit with the shared resolvers and triage, up to
          MAX_FILES files each. One thread per repository; resumable.
verdicts  adds the reader's judgement: `id|likely, unclear or unlikely|reason`.
build     rewrites PSYARXIV_LEADS.md from the CSVs.

Tracked: psyarxiv_seen.csv (every preprint handled), leads/psyarxiv_leads.csv
and PSYARXIV_LEADS.md. Abstracts stay in runs/, which is ignored.

Reserved sources are dropped silently before anything is written (reserved.py).
View-only keys and preview tokens in data links are never written to a tracked file.
"""
from __future__ import annotations

import argparse
import csv
import datetime as dt
import io
import json
import multiprocessing
import os
import re
import signal
import sys
import threading
import time
import zipfile
from collections import Counter, defaultdict
from concurrent.futures import ProcessPoolExecutor, ThreadPoolExecutor
from pathlib import Path
from urllib.parse import urlparse

import requests

import irw_batch_updated as bu
import irw_discover_updated as du
import reserved
import seen_set

HERE = Path(__file__).resolve().parent
RUN = HERE / "runs" / "psyarxiv"
SEEN = HERE / "psyarxiv_seen.csv"
LEADS = HERE / "leads" / "psyarxiv_leads.csv"
PAGE = HERE / "PSYARXIV_LEADS.md"

API = "https://www.psyarxiv.org/api/v1/preprints"
SITE = "https://www.psyarxiv.org/preprint/"
UA = {"User-Agent": "preprint-data-scout/1.0"}

MAX_FILES = 6                      # files opened per deposit
MAX_LINKS = 4                      # deposits opened per preprint
MAX_BYTES = 60 * 1024 * 1024       # per data file, zipped or not
MAX_ZIP = 120 * 1024 * 1024        # per archive
TWO_AT_ONCE = {"github"}
MIN_GAP = {"zenodo.org": 2.5, "api.osf.io": 1.0}   # seconds between requests; others 0.5
MAX_WAIT = 300                     # longest single wait on a 429
RETRY_DAYS, MAX_TRIES = 7, 4       # deposits are often still private on day one

TABLES = tuple(bu.TABULAR_EXT)     # members read from an archive: never a zip in a zip

SEEN_COLS = ["id", "first_posted", "has_data", "flag", "last_tried", "tries"]
LEAD_COLS = ["found", "id", "title", "first_posted", "deposit", "flag", "data_file",
             "n_participants", "n_items", "n_responses", "licence", "reasons",
             "verdict", "verdict_reason", "ben_verdict", "ben_note"]

# Best first: the flag kept for a deposit is the best of its files.
RANK = ["good", "human_assistance", "needs_local", "pii_suspected", "below_min_n", "not_item_response",
        "file_too_large", "license_restricted", "already_in_irw", "not_public",
        "download_failed", "error", "no_resolver", "no_usable_file"]
RETRY = {"not_public", "download_failed", "error"}
# OSF answers 403 to cloud servers (seen 2026-12-31) and 200 to a personal computer.
# Such a deposit is `needs_local`, never `not_public`: `fetch --pending` picks it up.
_osf_refuses = False
# A deposit nobody could open is a lead only if the abstract says so.
LEAD_FLAGS = {"good", "human_assistance"}
VERDICTS = {"likely", "unclear", "unlikely"}


# -- small files -------------------------------------------------------------

def read_csv(path) -> list[dict]:
    if not Path(path).exists():
        return []
    with open(path, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def write_csv(path, cols, rows) -> None:
    tmp = str(path) + ".tmp"
    with open(tmp, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=cols, restval="", extrasaction="ignore",
                           lineterminator="\n")
        w.writeheader()
        w.writerows(rows)
    os.replace(tmp, path)


def read_jsonl(path) -> list[dict]:
    if not Path(path).exists():
        return []
    return [json.loads(x) for x in Path(path).read_text(encoding="utf-8").splitlines() if x]


# -- identifiers -------------------------------------------------------------

def paper_text(p: dict) -> str:
    """Every identifier of a preprint, in the old (OSF) and new DOI forms."""
    i = p["id"]
    return " ".join([f"https://doi.org/10.31234/{i}", f"https://doi.org/10.31234/osf.io/{i}",
                     f"https://osf.io/{i}", SITE + i,
                     f"https://doi.org/{p['publicationDoi']}" if p.get("publicationDoi") else "",
                     p.get("title") or "", p.get("abstract") or "", *(p.get("links") or [])])


def public_link(url: str) -> str:
    """The link without its query or fragment, which can hold an access key.
    Dataverse keeps its record id in the query, so persistentId survives."""
    u = urlparse(url.strip())
    keep = re.search(r"persistentId=[^&#\s]+", u.query or "")
    return f"{u.scheme}://{u.netloc}{u.path.rstrip(')')}" + (f"?{keep.group(0)}" if keep else "")


def host_group(url: str) -> str:
    """Which queue a link belongs to, without a request."""
    u = url.lower()
    for name, pats in {
            "osf": ("osf.io",), "zenodo": ("zenodo",), "github": ("github.com",),
            "figshare": ("figshare",), "mendeley": ("mendeley", "10.17632"),
            }.items():
        if any(x in u for x in pats):
            return name
    return "other"


# -- fetch -------------------------------------------------------------------

def api_get(url: str, params=None) -> dict:
    for attempt in range(4):
        try:
            r = requests.get(url, params=params, headers=UA, timeout=40)
            if r.status_code not in (429, 500, 502, 503, 504):
                r.raise_for_status()
                return r.json()
            err = f"HTTP {r.status_code}"
        except (requests.ConnectionError, requests.Timeout) as e:
            err = type(e).__name__
        time.sleep(4 * (attempt + 1))
    raise RuntimeError(f"PsyArXiv API failed: {err}")


def list_window(start: str, end: str) -> list[dict]:
    out, page = {}, 1
    while True:
        d = api_get(API, {"from": start, "to": end, "sort": "oldest",
                          "per_page": 100, "page": page})
        for p in d["results"]:
            out[p["id"]] = p
        if not d["results"] or page * 100 >= d["total"]:
            break
        page += 1
    # Papers posted while paging can shift a page; a real shortfall is an error.
    if len(out) < d["total"] - 5:
        raise RuntimeError(f"PsyArXiv listed {d['total']} preprints but returned {len(out)}")
    return list(out.values())


def due(row: dict, today: dt.date) -> bool:
    """Should a preprint already in the ledger be tried again?"""
    return (row["flag"] in RETRY and int(row["tries"] or 0) < MAX_TRIES
            and (today - dt.date.fromisoformat(row["last_tried"])).days >= RETRY_DAYS)


def fetch(start: str, end: str, today: dt.date, pending: bool = False) -> None:
    seen = {r["id"]: r for r in read_csv(SEEN)}
    listed = [] if pending else list_window(start, end)
    retry = {i for i, r in seen.items()
             if (r["flag"] == "needs_local" if pending else due(r, today))}
    # A link can be added after posting: look again at papers that had none.
    todo = [p for p in listed if p["id"] not in seen
            or (p["hasData"] and seen[p["id"]]["has_data"] == "0")]
    have = {p["id"] for p in todo}
    todo += [{"id": i, "hasData": True} for i in sorted(retry - have)]

    def detail(p):
        if p["hasData"]:
            d = api_get(f"{API}/{p['id']}")
            p = {**p, **d, "links": d.get("dataLinks") or []}
        keep = ("id", "title", "abstract", "tags", "firstPostedAt", "publicationDoi", "hasData")
        return {**{k: p.get(k) for k in keep}, "links": p.get("links") or []}

    with ThreadPoolExecutor(3) as ex:
        papers = list(ex.map(detail, todo))
    papers = [p for p in papers if not reserved.text_is_reserved(paper_text(p))]

    RUN.mkdir(parents=True, exist_ok=True)
    for old in [*RUN.glob("abstracts*.txt"), RUN / "results.jsonl"]:
        old.unlink(missing_ok=True)
    with open(RUN / "papers.jsonl", "w", encoding="utf-8") as f:
        for p in papers:
            f.write(json.dumps(p) + "\n")
    papers.sort(key=lambda p: not p["links"])
    for n in range(0, len(papers), 40):
        (RUN / f"abstracts{n // 40 + 1:02d}.txt").write_text("\n\n".join(
            f"## {p['id']} | data link: {'yes' if p['links'] else 'no'}\n{p['title']}\n"
            f"Tags: {', '.join(p.get('tags') or [])}\n{p.get('abstract') or '(no abstract)'}"
            for p in papers[n:n + 40]) + "\n", encoding="utf-8")
    print(f"{'pending OSF deposits' if pending else f'window {start}..{end}'}: {len(listed)} listed, {len(papers)} to handle "
          f"({sum(bool(p['links']) for p in papers)} with data links, {len(retry)} retries)")


# -- triage ------------------------------------------------------------------

class Paced:
    """`requests` for the shared resolvers, with a gap per host and a wait on 429.
    Without it one throttled minute at Zenodo reads as a string of dead deposits."""
    _next, _lock = defaultdict(float), threading.Lock()

    def __getattr__(self, name):
        return getattr(requests, name)

    def _call(self, fn, url, **kw):
        host = urlparse(url).netloc.lower()
        for attempt in range(4):
            with self._lock:
                at = max(time.time(), self._next[host])
                self._next[host] = at + MIN_GAP.get(host, 0.5)
            time.sleep(max(0, at - time.time()))
            resp = fn(url, **kw)
            if resp.status_code != 429 or attempt == 3:
                return resp
            try:
                wait = float(resp.headers.get("Retry-After") or 0)
            except ValueError:
                wait = 0
            with self._lock:       # hold every thread off this host, not just this one
                self._next[host] = max(self._next[host], time.time()
                                       + min(MAX_WAIT, wait or 30 * 2 ** attempt))

    def get(self, url, **kw):
        return self._call(requests.get, url, **kw)

    def head(self, url, **kw):
        return self._call(requests.head, url, **kw)


_DATA_NAME = re.compile(r"data|raw|resp|item|survey|study|wave|exp", re.I)
_SKIP_MEMBER = re.compile(r"(^|/)(__MACOSX|\.git|node_modules|renv|\._)|sessioninfo", re.I)
FILE_SECONDS = 60                  # a file that takes longer is left for a person
_pool = None                       # parsing processes; None parses in this one


def pick_files(files, limit=MAX_FILES):
    """(kept, how many were left out). Documentation last, data-like names first,
    then larger first."""
    order = sorted(files, key=lambda f: (bu._looks_like_documentation(f[1]),
                                         not _DATA_NAME.search(f[1]), -(f[2] or 0)))
    return order[:limit], max(0, len(order) - limit)


def zip_tables(content: bytes):
    """[(name, size, reader)] for the tabular members of an archive."""
    z = zipfile.ZipFile(io.BytesIO(content))
    return [(i.filename, i.file_size, lambda i=i: z.read(i)) for i in z.infolist()
            if i.filename.lower().endswith(TABLES) and not i.is_dir()
            and not _SKIP_MEMBER.search(i.filename) and i.file_size <= min(
                MAX_BYTES, bu.format_ceiling(i.filename))]


def zip_licence(content: bytes) -> str:
    """The licence of a repository archive, from its top-level LICENSE file."""
    z = zipfile.ZipFile(io.BytesIO(content))
    for n in z.namelist():
        if re.fullmatch(r"[^/]+/licen[cs]e(\.\w+)?", n, re.I):
            t = " ".join(z.read(n)[:4000].decode("utf-8", "replace").lower().split())
            for pat, name in [(r"cc0|creative commons zero", "cc0"),
                              (r"attribution-noncommercial-noderiv", "cc-by-nc-nd"),
                              (r"attribution-noderiv", "cc-by-nd"),
                              (r"attribution-noncommercial-sharealike", "cc-by-nc-sa"),
                              (r"attribution-noncommercial", "cc-by-nc"),
                              (r"attribution-sharealike", "cc-by-sa"),
                              (r"attribution 4|creative commons attribution", "cc-by"),
                              (r"gnu general public", "gpl"),
                              (r"mit license|permission is hereby granted, free", "mit (code licence)"),
                              (r"apache license", "apache (code licence)")]:
                if re.search(pat, t):
                    return name
            return "see LICENSE file"
    return ""


class TooSlow(Exception):
    pass


def _alarm(*_):
    raise TooSlow


def triage_content(content: bytes, name: str) -> dict:
    return _pool.submit(_triage_content, content, name).result() if _pool else _triage_content(content, name)


def _triage_content(content: bytes, name: str) -> dict:
    timed = threading.current_thread() is threading.main_thread()
    if timed:
        signal.signal(signal.SIGALRM, _alarm)
        signal.alarm(FILE_SECONDS)
    try:
        t = bu.triage_dataset(bu.load_table(content, filename=os.path.basename(name)))
        hint = bu.reread_hint(content, os.path.basename(name), t)
    except TooSlow:
        return {"flag": "file_too_large", "data_file": name,
                "reasons": f"reading it took over {FILE_SECONDS} seconds"}
    finally:
        if timed:
            signal.alarm(0)
    m = t.metadata or {}
    return {"flag": t.flag, "data_file": name,
            "reasons": " | ".join(([hint] if hint else []) + list(t.reasons))[:300],
            **{k: m.get(k, "") for k in ("n_participants", "n_items", "n_responses")}}


def best(rows: list[dict]) -> dict:
    return min(rows, key=lambda r: (RANK.index(r["flag"]), -int(r.get("n_responses") or 0)))


def triage_files(files) -> dict:
    """Open the most promising files and keep the best verdict."""
    chosen, left = pick_files(files)
    rows = []
    for url, name, _size in chosen:
        try:
            is_zip = name.lower().endswith(".zip")
            limit = MAX_ZIP if is_zip else min(MAX_BYTES, bu.format_ceiling(name))
            content = bu.polite_get(url, max_bytes=limit).content
            if not is_zip:
                rows.append(triage_content(content, name))
                continue
            members, more = pick_files([(r, n, s) for n, s, r in zip_tables(content)])
            left += more
            if not members:
                rows.append({"flag": "no_usable_file", "data_file": name,
                             "reasons": "archive holds no tabular file"})
            for read, member, _ in members:
                try:
                    rows.append(triage_content(read(), f"{name}:{member}"))
                except Exception as e:
                    rows.append({"flag": "error", "data_file": f"{name}:{member}",
                                 "reasons": f"{type(e).__name__}: {e}"[:200]})
        except bu.FileTooLarge as e:
            rows.append({"flag": "file_too_large", "data_file": name, "reasons": str(e)})
        except Exception as e:
            rows.append({"flag": "error", "data_file": name, "reasons": type(e).__name__})
    out = dict(best(rows))
    pii = [r["data_file"] for r in rows if r["flag"] == "pii_suspected"]
    if pii and out["flag"] != "pii_suspected":
        out["reasons"] = f"ANOTHER FILE MAY HOLD IDENTIFIERS ({pii[0]}) | " + out["reasons"]
    if left:
        out["reasons"] += f" | {left} more tabular file(s) not opened"
    return out


def github_deposit(link: str) -> dict:
    m = re.search(r"github\.com/([\w.-]+)/([\w.-]+)", link)
    if not m:
        return {"flag": "no_resolver", "reasons": "not a repository link"}
    owner, repo = m.group(1), re.sub(r"\.git$", "", m.group(2))
    url = f"https://codeload.github.com/{owner}/{repo}/zip/HEAD"
    content = bu.polite_get(url, max_bytes=MAX_ZIP).content
    lic = zip_licence(content)
    members, left = pick_files([(r, n, s) for n, s, r in zip_tables(content)])
    if not members:
        return {"flag": "no_usable_file", "licence": lic, "reasons": "no tabular file in the repository"}
    rows = []
    for read, name, _ in members:
        try:
            rows.append(triage_content(read(), name))
        except Exception as e:
            rows.append({"flag": "error", "data_file": name, "reasons": f"{type(e).__name__}: {e}"[:200]})
    out = {**best(rows), "licence": lic}
    if left:
        out["reasons"] += f" | {left} more tabular file(s) not opened"
    return out


def open_deposit(link: str, known) -> dict | None:
    """Triage one data link. None means reserved: say nothing about it.
    `known(doi, url)` tells whether IRW has or has logged the deposit."""
    link = re.sub(r"[)\].,;]+$", "", link.strip())
    if re.match(r"10\.\d{4,9}/", link):
        link = "https://doi.org/" + link
    try:
        landing = bu._landing_url(link)
        doi_m = bu._RE_BARE_DOI.search(link) or bu._RE_BARE_DOI.search(landing)
        doi = doi_m.group(0) if doi_m else ""
        if reserved.is_reserved(doi, landing, link):
            return None
        if _osf_refuses and host_group(landing) == "osf":
            return {"flag": "needs_local", "reasons": "OSF refuses this machine; run `fetch --pending` elsewhere"}
        if known(doi, landing) or known("", link):
            return {"flag": "already_in_irw", "reasons": "deposit already in IRW or logged by an earlier run"}
        if host_group(landing) == "github":
            return github_deposit(landing)
        source = ""
        if bu._host_resolver(landing) is None:
            if doi and ("/dataset.xhtml" in landing or bu._is_dataverse_host(landing)):
                source = "dataverse"
            elif not re.search(r"articles/(?:[^/?#]+/)*?\d{4,}", landing):
                return {"flag": "no_resolver", "reasons": f"host not supported: {urlparse(landing).netloc}"}
        files, lic, big = bu.resolve_data_files({"source": source, "url": landing, "doi": doi})
        lic, blocked, _ = bu.check_license(lic)
        if blocked:
            return {"flag": "license_restricted", "licence": lic, "reasons": "licence forbids reshaping"}
        if not files:
            return ({"flag": "file_too_large", "licence": lic, "reasons": str(big[:3])[:200]} if big else
                    {"flag": "no_usable_file", "licence": lic, "reasons": "no tabular file or zip in the deposit"})
        return {**triage_files(files), "licence": lic}
    except Exception as e:
        s = str(e)
        private = re.search(r"\b(401|403|404|410)\b", s)
        flag = "file_too_large" if isinstance(e, bu.FileTooLarge) else (
            "not_public" if private else "download_failed")
        # The message can quote the URL, and the URL can hold an access key.
        return {"flag": flag, "reasons": f"{type(e).__name__}"
                + (f" HTTP {private.group(1)}" if private else "")}


def osf_refuses() -> bool:
    try:
        return requests.get("https://api.osf.io/v2/", headers=UA, timeout=30).status_code == 403
    except requests.RequestException:
        return False


def known_deposits():
    exclude = du._load_auto_exclusions()
    ledgers = seen_set.seen_set()

    def known(doi, url):
        d = doi or du._extract_doi_from_url(url) or ""
        return bool((d and du.is_excluded(d, exclude)) or (d and seen_set.is_seen(ledgers, d))
                    or (url and "doi.org" not in url and seen_set.is_seen(ledgers, public_link(url))))
    return known


def triage(max_minutes: float) -> None:
    bu.UA = UA
    bu.requests = Paced()
    global _osf_refuses
    _osf_refuses = osf_refuses()
    if _osf_refuses:
        print("OSF REFUSES THIS MACHINE (403): its deposits are recorded as needs_local")
    bu.TABULAR_EXT = TABLES + (".zip",)      # make the shared resolvers list archives too

    done = {(r["id"], r["n"]) for r in read_jsonl(RUN / "results.jsonl")}
    known = known_deposits()
    queues, no_time = defaultdict(list), []
    for p in read_jsonl(RUN / "papers.jsonl"):
        for n, link in enumerate(p["links"][:MAX_LINKS]):
            if (p["id"], n) not in done:
                queues[host_group(link)].append((p["id"], n, link))
    print("to open:", {k: len(v) for k, v in queues.items()}, flush=True)
    end, lock = time.time() + 60 * max_minutes, threading.Lock()

    def work(jobs):
        for i, (pid, n, link) in enumerate(jobs):
            if time.time() > end:
                no_time.extend(jobs[i:])
                return
            r = open_deposit(link, known)
            r = {"flag": "reserved"} if r is None else {
                **r, "deposit": public_link(link), "key_link": bool(re.search(r"view_only|token=", link))}
            with lock, open(RUN / "results.jsonl", "a", encoding="utf-8") as f:
                f.write(json.dumps({"id": pid, "n": n, **r}, default=str) + "\n")

    # One thread per repository; two where the repository allows that pace.
    jobs = [q[i::2] if k in TWO_AT_ONCE else q for k, q in queues.items()
            for i in range(2 if k in TWO_AT_ONCE else 1)]
    global _pool
    with ProcessPoolExecutor(max(1, min(4, (os.cpu_count() or 2) // 2)),
                             mp_context=multiprocessing.get_context("spawn"),
                             max_tasks_per_child=50) as _pool, ThreadPoolExecutor(max(1, len(jobs))) as ex:
        for fut in [ex.submit(work, q) for q in jobs]:
            fut.result()
    _pool = None
    if no_time:
        print(f"TIME LIMIT: {len(no_time)} links not opened. Run triage again before going on.")
        sys.exit(3)
    record()


def record(today: str = "") -> None:
    """Fold a finished triage into the ledger and the leads file."""
    today = today or dt.date.today().isoformat()
    results = defaultdict(list)
    for r in read_jsonl(RUN / "results.jsonl"):
        results[r["id"]].append(r)
    seen = {r["id"]: r for r in read_csv(SEEN)}
    leads = {(r["id"], r["deposit"]): r for r in read_csv(LEADS)}
    counts = Counter()
    for p in read_jsonl(RUN / "papers.jsonl"):
        rows = results.get(p["id"], [])
        if any(r["flag"] == "reserved" for r in rows):
            continue
        flag = best(rows)["flag"] if rows else "no_data_link"
        counts[flag] += 1
        old = seen.get(p["id"], {})
        if old.get("last_tried") != today or old.get("flag") != flag:
            seen[p["id"]] = {"id": p["id"], "first_posted": (p["firstPostedAt"] or "")[:10],
                             "has_data": int(bool(p["links"])), "flag": flag, "last_tried": today,
                             "tries": int(old.get("tries") or 0) + bool(rows)}
        for r in rows:
            if r["flag"] not in LEAD_FLAGS:
                continue
            old = leads.get((p["id"], r["deposit"]), {})
            why = r.get("reasons", "")
            if r.get("key_link"):
                why = "PRIVATE LINK: the deposit was reached with an access key | " + why
            leads[p["id"], r["deposit"]] = {
                **r, "reasons": why, "found": old.get("found") or today, "title": p["title"],
                "first_posted": (p["firstPostedAt"] or "")[:10],
                **{k: old.get(k, "") for k in ("verdict", "verdict_reason", "ben_verdict", "ben_note")}}
    write_csv(SEEN, SEEN_COLS, sorted(seen.values(), key=lambda r: (r["first_posted"], r["id"])))
    write_leads(leads.values())
    print("papers by best flag:", dict(counts.most_common()))


def write_leads(rows) -> None:
    rows = reserved.drop_reserved(rows)
    write_csv(LEADS, LEAD_COLS, sorted(rows, key=lambda r: (r["found"], r["id"], r["deposit"])))


# -- the reader's verdicts, and the page ---------------------------------------

def verdicts(path: str) -> None:
    """`id|verdict|reason` per line. A `likely` paper with no lead row yet (no
    data link, or a deposit no code could open) gets one, to be opened by hand."""
    papers = {p["id"]: p for p in read_jsonl(RUN / "papers.jsonl")}
    results = defaultdict(list)
    for r in read_jsonl(RUN / "results.jsonl"):
        results[r["id"]].append(r)
    leads = read_csv(LEADS)
    today, bad = dt.date.today().isoformat(), []
    for line in Path(path).read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        parts = [x.strip() for x in line.split("|", 2)]
        if len(parts) != 3 or parts[1] not in VERDICTS or not (
                parts[0] in papers or any(r["id"] == parts[0] for r in leads)):
            bad.append(line)
            continue
        pid, verdict, why = parts
        mine = [r for r in leads if r["id"] == pid]
        rows = results.get(pid, [])
        if not mine and verdict == "likely" and not any(
                r["flag"] in ("reserved", "already_in_irw", "license_restricted", "below_min_n") for r in rows):
            p, r = papers[pid], best(rows) if rows else {}
            mine = [{"found": today, "id": pid, "title": p["title"],
                     "first_posted": (p["firstPostedAt"] or "")[:10], "deposit": r.get("deposit", ""),
                     "flag": r.get("flag", "no_data_link"), "data_file": r.get("data_file", ""),
                     "licence": r.get("licence", ""), "reasons": r.get("reasons", "")}]
            leads += mine
        for r in mine:
            r["verdict"], r["verdict_reason"] = verdict, why
    write_leads(leads)
    if bad:
        sys.exit("not recorded (bad id, verdict or format):\n" + "\n".join(bad[:20]))


def cell(s) -> str:
    return re.sub(r"\s+", " ", str(s or "")).replace("|", "/").strip()


def build() -> str:
    rows = [r for r in read_csv(LEADS)]
    open_ = [r for r in rows if not r["ben_verdict"]]
    groups = [
        ("Ready to look at", lambda r: r["flag"] == "good" and r["verdict"] != "unlikely"),
        ("Likely, but a person has to map the columns",
         lambda r: r["flag"] == "human_assistance" and r["verdict"] == "likely"),
        ("Likely from the abstract, data not opened",
         lambda r: r["flag"] not in LEAD_FLAGS and r["verdict"] == "likely"),
        ("Unclear", lambda r: r["flag"] == "human_assistance" and r["verdict"] in ("unclear", "")),
    ]
    out = ["# PsyArXiv leads", "",
           "Generated by `irw_discover_psyarxiv.py build`; do not edit. To settle a lead, fill "
           "`ben_verdict` (`build`, `skip` or `later`) in `leads/psyarxiv_leads.csv` and it leaves this page.",
           "", "Sizes are the automatic read of one file and can be wrong. The licence is the deposit's, "
           "not the preprint's. `unknown` means none was found.", ""]
    for title, test in groups:
        g = sorted((r for r in open_ if test(r)), key=lambda r: (r["found"], int(r["n_responses"] or 0)),
                   reverse=True)
        out += [f"## {title} ({len(g)})", ""]
        if g:
            out += ["| Found | Paper | Data | People x items | Licence | Note |", "|---|---|---|---|---|---|"]
        for r in g:
            size = f"{r['n_participants']} x {r['n_items']}" if r["n_participants"] else ""
            data = f"[{cell(r['data_file']) or 'deposit'}]({r['deposit']})" if r["deposit"] else "none declared"
            note = cell(r["verdict_reason"]) or cell(r["reasons"])[:160]
            if "PRIVATE LINK" in r["reasons"]:
                note = "**Private link.** " + note
            if "IDENTIFIERS" in r["reasons"]:
                note = "**Check for identifiers.** " + note
            out.append(f"| {r['found']} | [{cell(r['title'])}]({SITE}{r['id']}) | {data} | {size} "
                       f"| {cell(r['licence']) or 'unknown'} | {note} |")
        out.append("")
    text = "\n".join(out)
    PAGE.write_text(text, encoding="utf-8")
    return text


def main(argv=None) -> None:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    f = sub.add_parser("fetch")
    f.add_argument("--days", type=int, default=7)
    f.add_argument("--from", dest="start")
    f.add_argument("--to", dest="end")
    f.add_argument("--pending", action="store_true", help="only papers whose OSF deposit is still unopened")
    t = sub.add_parser("triage")
    t.add_argument("--max-minutes", type=float, default=40)
    sub.add_parser("verdicts").add_argument("path")
    sub.add_parser("build")
    a = ap.parse_args(argv)
    os.chdir(HERE)          # the shared modules read their ledgers relative to here
    reserved._load()        # no key, no run
    today = dt.date.today()
    if a.cmd == "fetch":
        fetch(a.start or (today - dt.timedelta(days=a.days)).isoformat(),
              a.end or today.isoformat(), today, a.pending)
    elif a.cmd == "triage":
        triage(a.max_minutes)
    elif a.cmd == "verdicts":
        verdicts(a.path)
    else:
        build()


if __name__ == "__main__":
    main()
