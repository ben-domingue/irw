"""Find articles newly registered with Crossref in the journals of journals.csv and fetch their abstracts.

Usage: python fetch_articles.py [--days 45] [--until YYYY-MM-DD] [--out runs/<date>]
Writes <out>/articles.json (gitignored: abstracts are never committed), <out>/part*.txt (the same
abstracts in pieces small enough to read one at a time) and <out>/fetch_summary.json.

The window (45 days for a fortnightly run) overlaps the previous run by about 30 days, because abstracts
and records arrive late. seen_dois.csv removes repeats; a DOI goes in there only once it has been
screened (record_screened.py), so an article with no abstract yet is tried again on the next run.
"""
import argparse, csv, datetime as dt, html, json, re, time, urllib.error, urllib.parse, urllib.request
from collections import Counter
from pathlib import Path

HERE = Path(__file__).parent
UA = {"User-Agent": "article-idea-scout/0.1"}
NOTICE = re.compile(r"^\W*(correction|corrigendum|erratum|retraction|expression of concern|editorial board|issue information|"
                    r"acknowledg\w+ of (ad hoc )?review|call for (papers|nominations)|supplemental material for)", re.I)


def get(url, tries=4):
    for k in range(tries):
        try:
            return json.loads(urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=60).read())
        except Exception as e:
            err = e
            if isinstance(e, urllib.error.HTTPError) and e.code in (400, 404): break
            if k < tries - 1: time.sleep(3 * (k + 1))
    raise err


def norm_doi(d):
    return re.sub(r"^(https?://(dx\.)?doi\.org/|doi:)", "", (d or "").strip().lower())


def clean(s):
    return " ".join(html.unescape(re.sub(r"<[^>]+>", " ", html.unescape(s or ""))).split())


def window(until, days):
    return (until - dt.timedelta(days=days)).isoformat(), until.isoformat()


def keep_new(items, seen):
    """Drop DOIs already screened, repeats within the batch, and notices that are not articles."""
    out, have = [], set(seen)
    for a in items:
        if a["doi"] in have or not a["title"] or NOTICE.search(a["title"]): continue
        have.add(a["doi"]); out.append(a)
    return out


def crossref_items(J, start, end):
    """All journals in one query (Crossref ORs repeated issn filters); a request per journal took minutes."""
    by = {j["issn"].upper(): j for j in J}
    items, cursor = [], "*"
    while True:
        q = urllib.parse.urlencode({"filter": ",".join([f"from-created-date:{start}", f"until-created-date:{end}", "type:journal-article"] + [f"issn:{i}" for i in by]),
                                    "rows": 500, "cursor": cursor, "select": "DOI,title,abstract,author,created,ISSN"})
        m = get(f"https://api.crossref.org/works?{q}")["message"]
        for w in m["items"]:
            j = next((by[i.upper()] for i in w.get("ISSN", []) if i.upper() in by), None)
            if j is None: continue
            au = [x.get("family") or x.get("name") or "" for x in w.get("author", [])]
            items.append(dict(doi=norm_doi(w["DOI"]), title=clean((w.get("title") or [""])[0]), journal=j["journal"], tier=j["tier"],
                              authors=au, created=w["created"]["date-time"][:10], abstract=re.sub(r"^abstract\s+", "", clean(w.get("abstract")), flags=re.I),
                              abstract_source="crossref" if w.get("abstract") else "", pmcid=""))
        if len(m["items"]) < 500:
            if len(items) < m["total-results"]: print(f"warning: {m['total-results']} results reported, {len(items)} kept")
            return items
        cursor = m["next-cursor"]


def europepmc_items(J, start, end):
    """The same journals in Europe PMC, by the date a record was created. It lacks about a dozen of the
    journals but holds abstracts Crossref does not, and it is reachable where Crossref is blocked."""
    by = {j["issn"].upper(): j for j in J}
    q = "(" + " OR ".join(f'ISSN:"{i}"' for i in by) + f") AND CREATION_DATE:[{start} TO {end}]"
    items, cursor = [], "*"
    while True:
        r = get("https://www.ebi.ac.uk/europepmc/webservices/rest/search?" + urllib.parse.urlencode(
            {"query": q, "format": "json", "resultType": "core", "pageSize": 500, "cursorMark": cursor}))
        L = r["resultList"]["result"]
        for x in L:
            jr = x.get("journalInfo", {}).get("journal", {})
            j = by.get((jr.get("issn") or "").upper()) or by.get((jr.get("essn") or "").upper())
            title = clean(x.get("title")).rstrip(".")
            if not x.get("doi"): continue
            items.append(dict(doi=norm_doi(x["doi"]), title=title, journal=j["journal"] if j else clean(jr.get("title")), tier=j["tier"] if j else "",
                              authors=[(y.get("lastName") or "") for y in x.get("authorList", {}).get("author", [])], created=x.get("dateOfCreation", ""),
                              abstract=clean(x.get("abstractText")), abstract_source="europepmc" if x.get("abstractText") else "", pmcid=x.get("pmcid", "")))
        if len(L) < 500 or r.get("nextCursorMark") in (None, cursor): return items
        cursor = r["nextCursorMark"]


def combine(first, second):
    """One entry per DOI; the first source wins and the second fills its gaps."""
    by = {a["doi"]: a for a in first}
    for b in second:
        a = by.setdefault(b["doi"], b)
        a["pmcid"] = a["pmcid"] or b["pmcid"]
        if not a["abstract"]: a["abstract"], a["abstract_source"] = b["abstract"], b["abstract_source"]
    return list(by.values())


def europepmc(items):
    """Fill missing abstracts and PMC ids. Returns the number of failed requests."""
    by, failed = {a["doi"]: a for a in items}, 0
    D = list(by)
    for i in range(0, len(D), 20):
        q = " OR ".join(f'DOI:"{d}"' for d in D[i:i + 20])
        try:
            r = get("https://www.ebi.ac.uk/europepmc/webservices/rest/search?" + urllib.parse.urlencode(
                {"query": q, "format": "json", "resultType": "core", "pageSize": 100}))
        except Exception:
            failed += 1; continue
        for x in r.get("resultList", {}).get("result", []):
            a = by.get(norm_doi(x.get("doi")))
            if a is None: continue
            a["pmcid"] = a["pmcid"] or x.get("pmcid", "")
            if not a["abstract"] and x.get("abstractText"):
                a["abstract"], a["abstract_source"] = clean(x["abstractText"]), "europepmc"
    return failed


def pubmed(items):
    """Last try for abstracts still missing. Returns the number of failed requests."""
    import xml.etree.ElementTree as ET
    need = {a["doi"]: a for a in items if not a["abstract"]}
    D, failed = list(need), 0
    base = "https://eutils.ncbi.nlm.nih.gov/entrez/eutils/"
    for i in range(0, len(D), 40):
        try:
            ids = get(base + "esearch.fcgi?" + urllib.parse.urlencode({"db": "pubmed", "retmode": "json", "retmax": 200,
                      "term": " OR ".join(f'"{d}"[aid]' for d in D[i:i + 40])}))["esearchresult"].get("idlist", [])
            time.sleep(0.4)
            if not ids: continue
            raw = urllib.request.urlopen(urllib.request.Request(base + "efetch.fcgi?db=pubmed&retmode=xml&id=" + ",".join(ids), headers=UA), timeout=40).read()
            time.sleep(0.4)
        except Exception:
            failed += 1; continue
        for p in ET.fromstring(raw).iter("PubmedArticle"):
            I = {x.get("IdType"): x.text for x in p.findall("./PubmedData/ArticleIdList/ArticleId")}
            a = need.get(norm_doi(I.get("doi")))
            t = " ".join("".join(n.itertext()) for n in p.findall(".//Article/Abstract/AbstractText")).strip()
            if a and t: a["abstract"], a["abstract_source"], a["pmcid"] = t, "pubmed", a["pmcid"] or I.get("pmc") or ""
    return failed


def write_parts(items, out, size=24000):
    for f in out.glob("part*.txt"): f.unlink()
    parts, n = [[]], 0
    for a in items:
        s = f"[{a['id']}] {a['title']} | {a['journal']}\n{a['abstract']}\n"
        if n + len(s.encode()) > size and parts[-1]: parts.append([]); n = 0
        parts[-1].append(s); n += len(s.encode())
    if items:
        for i, p in enumerate(parts, 1): (out / f"part{i:02d}.txt").write_text("\n".join(p))
    return len(parts) if items else 0


def read_seen(path=HERE / "seen_dois.csv"):
    return {norm_doi(r["doi"]) for r in csv.DictReader(open(path, newline=""))} if Path(path).exists() else set()


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--days", type=int, default=45); p.add_argument("--until", default=dt.date.today().isoformat()); p.add_argument("--out")
    o = p.parse_args()
    start, end = window(dt.date.fromisoformat(o.until), o.days)
    out = Path(o.out or HERE / "runs" / o.until); out.mkdir(parents=True, exist_ok=True)
    J = list(csv.DictReader(open(HERE / "journals.csv", newline="")))

    got, failed = {}, {}
    for name, f in (("crossref", crossref_items), ("europepmc", europepmc_items)):
        try: got[name] = f(J, start, end)
        except Exception as e: failed[name] = str(e)[:200]
    if not got: raise SystemExit(f"no source reachable, nothing to screen: {failed}")
    found = combine(got.get("crossref", []), got.get("europepmc", []))
    n = Counter(a["journal"] for a in found)
    new = keep_new(found, read_seen())
    f1, f2 = europepmc(new), pubmed(new)
    have = [a for a in new if a["abstract"]]
    for i, a in enumerate(have, 1): a["id"] = i
    (out / "articles.json").write_text(json.dumps(have, indent=1))
    S = dict(window=[start, end], sources_failed=failed, found_by={k: len(v) for k, v in got.items()}, found=len(found), new=len(new), with_abstract=len(have), no_abstract=len(new) - len(have),
             parts=write_parts(have, out), per_journal=dict(n),
             journals_with_nothing=[j["journal"] for j in J if not n[j["journal"]]],
             europepmc_failed_requests=f1, pubmed_failed_requests=f2)
    (out / "fetch_summary.json").write_text(json.dumps(S, indent=1))
    print(json.dumps(S, indent=1))


if __name__ == "__main__":
    main()
