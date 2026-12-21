"""Which version of each source deposit the conjoint tables were built from.

For every built or uploaded deposit in candidates.csv, list the deposit's released versions from its
repository's public API and pick the version that was current on the date the deposit was read
(automated_finding/codebook_at_ingest.csv, `recorded_at`; the latest date among the deposit's tables).
Flags deposits with a version released after that date: the source may differ from what the table holds.

Writes data/conjoint/source_versions.csv. Network only to public APIs, with no credentials:
Dataverse installations, Zenodo, figshare (and figshare-based portals), 4TU.ResearchData, Dryad,
Mendeley Data and OSF. Other repositories are listed with `repository = other` and left unchecked.

    python3 data/conjoint/source_versions.py            # all deposits
    python3 data/conjoint/source_versions.py --limit 20 # a quick test
"""
import argparse, csv, json, re, sys, time, urllib.error, urllib.parse, urllib.request
from datetime import date
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
UA = {"User-Agent": "irw-conjoint-provenance/0.1"}
# DOI prefixes whose deposits sit on a Dataverse installation (host found by resolving the DOI)
DATAVERSE = {"10.7910": "dataverse.harvard.edu", "10.17026": None, "10.34894": None, "10.18710": None,
             "10.5683": None, "10.58132": None, "10.34616": None, "10.15139": None, "10.57745": None}
FIGSHARE = {"10.6084", "10.25403", "10.15131", "10.48420"}


def get(url, as_json=True):
    for attempt in range(4):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=60) as r:
                body = r.read()
            time.sleep(0.25)
            return json.loads(body) if as_json else body
        except urllib.error.HTTPError as e:
            if e.code in (429, 500, 502, 503, 504) and attempt < 3:
                time.sleep(5 * (attempt + 1)); continue
            raise
        except (TimeoutError, urllib.error.URLError):
            if attempt < 3:
                time.sleep(5 * (attempt + 1)); continue
            raise


def resolve(doi, url=None):
    """Where a DOI (or a URL) redirects to, without following it further."""
    req = urllib.request.Request(url or "https://doi.org/" + doi, headers=UA)
    class NoRedirect(urllib.request.HTTPRedirectHandler):
        def redirect_request(self, *a, **k): return None
    try:
        urllib.request.build_opener(NoRedirect).open(req, timeout=60)
    except urllib.error.HTTPError as e:
        if e.code in (301, 302, 303, 307, 308):
            return e.headers["Location"]
        raise
    return None


def dataverse(doi, host):
    if host is None:
        host = urllib.parse.urlparse(resolve(doi)).netloc
    d = get(f"https://{host}/api/datasets/:persistentId/versions?persistentId=doi:{doi.upper()}")
    vs = [(f"{v['versionNumber']}.{v.get('versionMinorNumber', 0)}", (v.get("releaseTime") or "")[:10])
          for v in d["data"] if v.get("versionState") == "RELEASED"]
    deacc = any(v.get("versionState") == "DEACCESSIONED" for v in d["data"])
    return host, vs, "deaccessioned version(s)" if deacc else ""


def zenodo(doi):
    asked = re.search(r"zenodo\.(\d+)$", doi).group(1)
    # a concept DOI (all versions) is redirected to the latest record and pins no version
    r = get(f"https://zenodo.org/api/records/{asked}")
    rec = str(r["id"])
    d = get(f"https://zenodo.org/api/records/{rec}/versions?size=25&allversions=true")
    vs = sorted((str(h["metadata"]["relations"]["version"][0]["index"] + 1), h["metadata"].get("publication_date") or h["created"][:10])
                for h in d["hits"]["hits"])
    pinned = str(r["metadata"]["relations"]["version"][0]["index"] + 1) if rec == asked else ""
    note = "" if d["hits"]["total"] <= 25 else "more than 25 versions; list truncated"
    return "zenodo.org", vs, note, pinned


def figshare_like(doi, api):
    url = resolve(doi) or ""
    m = (re.search(r"/(\d+|[0-9a-f]{8}-[0-9a-f-]{27})(?:/(\d+))?/?$", url)
         or re.search(r"figshare\.(?:c\.)?(\d+)(?:\.v(\d+))?", doi))
    if not m:
        raise ValueError("no article id in " + url)
    art, pinned = m.group(1), (m.group(2) or "")
    if "figshare.c." in doi or "/collections/" in url:
        raise LookupError("a figshare collection: its versions are not listed")
    vs = []
    for v in get(f"{api}/articles/{art}/versions"):
        dv = get(v["url"])
        vs.append((str(v["version"]), (dv.get("published_date") or dv.get("created_date") or "")[:10]))
    return urllib.parse.urlparse(url).netloc, vs, "", pinned


def mendeley(doi):
    m = re.match(r"10\.17632/([a-z0-9]+)(?:\.(\d+))?$", doi)
    vs = [(str(v["version"]), v.get("publish_date", "")[:10]) for v in get(f"https://data.mendeley.com/public-api/datasets/{m.group(1)}/versions")]
    return "data.mendeley.com", vs, "", m.group(2) or ""


def dryad(doi):
    d = get("https://datadryad.org/api/v2/datasets/" + urllib.parse.quote("doi:" + doi, safe="") + "/versions")
    vs = [(str(i + 1), v.get("publicationDate") or "") for i, v in enumerate(d["_embedded"]["stash:versions"])]
    return "datadryad.org", vs, ""


def osf(doi):
    node = doi.split("osf.io/")[1]
    a = get(f"https://api.osf.io/v2/nodes/{node}/")["data"]["attributes"]
    return "osf.io", a["date_modified"][:10]


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--limit", type=int, default=0)
    args = ap.parse_args()
    read = {}
    for r in csv.DictReader(open(ROOT / "automated_finding/codebook_at_ingest.csv")):
        if r["source"] == "conj":
            read[r["table"]] = r["recorded_at"][:10]
    deps = [r for r in csv.DictReader(open(HERE / "candidates.csv")) if r["status"] in ("built", "uploaded")]
    if args.limit:
        deps = deps[: args.limit]
    out, today = [], date.today().isoformat()
    for i, r in enumerate(deps, 1):
        doi = r["doi"].strip().lower()
        tabs = [t for t in r["tables"].split(";") if t.strip()]
        dates = sorted({read[t.strip()] for t in tabs if t.strip() in read})
        rd = dates[-1] if dates else ""
        row = dict(doi=doi, repository="other", host="", tables=";".join(t.strip() for t in tabs), read_date=rd,
                   doi_pins_version="", version_read="", version_read_date="", latest_version="",
                   latest_version_date="", n_versions="", changed_since_read="unknown", checked=today, note="")
        if len(dates) > 1:
            row["note"] = f"tables read on {', '.join(dates)}; latest used"
        if not rd:
            row["note"] = "no read date in codebook_at_ingest.csv"
        pre = doi.split("/")[0]
        try:
            vs, pinned = None, ""
            if pre in DATAVERSE:
                row["repository"] = "dataverse"; row["host"], vs, n = dataverse(doi, DATAVERSE[pre])
            elif pre == "10.5281":
                row["repository"] = "zenodo"; row["host"], vs, n, pinned = zenodo(doi)
            elif pre in FIGSHARE:
                row["repository"] = "figshare"; row["host"], vs, n, pinned = figshare_like(doi, "https://api.figshare.com/v2")
            elif pre == "10.4121":
                row["repository"] = "4tu"; row["host"], vs, n, pinned = figshare_like(doi, "https://data.4tu.nl/v2")
            elif pre == "10.17632":
                row["repository"] = "mendeley"; row["host"], vs, n, pinned = mendeley(doi)
            elif pre == "10.5061":
                row["repository"] = "dryad"; row["host"], vs, n = dryad(doi)
            elif pre == "10.17605":
                row["repository"] = "osf"; row["host"], mod = osf(doi)
                n = f"OSF projects are not versioned; project last modified {mod}"
                if rd and mod <= rd:
                    row["changed_since_read"] = "no"
            else:
                n = "repository not checked"
            row["note"] = "; ".join(x for x in (row["note"], n) if x)
            if vs is not None:
                vs = [v for v in vs if v[1]]
                vs.sort(key=lambda v: (v[1], [int(p) for p in v[0].split(".")]))
                row["n_versions"] = len(vs)
                if vs:
                    row["latest_version"], row["latest_version_date"] = vs[-1]
                if pinned:
                    row["doi_pins_version"] = "yes"
                    hit = [v for v in vs if v[0] == pinned]
                    row["version_read"], row["version_read_date"] = (hit[0] if hit else (pinned, ""))
                elif rd:
                    before = [v for v in vs if v[1] <= rd]
                    if before:
                        row["version_read"], row["version_read_date"] = before[-1]
                if rd and vs:
                    row["changed_since_read"] = "yes" if any(v[1] > rd for v in vs) else "no"
        except LookupError as e:
            row["note"] = "; ".join(x for x in (row["note"], str(e)) if x)
        except Exception as e:  # recorded, not fatal: one deposit's API failure should not stop the sweep
            row["note"] = "; ".join(x for x in (row["note"], f"lookup failed: {type(e).__name__}: {str(e)[:120]}") if x)
        out.append(row)
        if i % 50 == 0:
            print(f"{i}/{len(deps)}", file=sys.stderr)
    with open(HERE / "source_versions.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(out[0]), quoting=csv.QUOTE_ALL); w.writeheader(); w.writerows(out)
    from collections import Counter
    print(Counter(r["changed_since_read"] for r in out), Counter(r["repository"] for r in out))


if __name__ == "__main__":
    main()
