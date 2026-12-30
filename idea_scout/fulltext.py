"""Fetch open-access full text from PubMed Central into the gitignored run folder.
Usage: python fulltext.py <run folder> <id> [<id> ...]   (ids as in articles.json)
Prints every paper that could not be read; ideas from those are marked abstract_only."""
import json, sys, urllib.request
import xml.etree.ElementTree as ET
from pathlib import Path


def text(article):
    body = article.find(".//body")
    if body is None: return ""
    L = []
    for e in body.iter():
        if e.tag == "title": L.append("\n## " + " ".join("".join(e.itertext()).split()))
        elif e.tag == "p": L.append(" ".join("".join(e.itertext()).split()))
    return "\n".join(L)


def main(run, ids):
    run = Path(run); S = {a["id"]: a for a in json.loads((run / "articles.json").read_text())}
    out = run / "ft"; out.mkdir(exist_ok=True)
    want = {S[i]["doi"]: i for i in ids}
    pmc = [S[i]["pmcid"].replace("PMC", "") for i in ids if S[i].get("pmcid")]
    got, err = {}, ""
    for k in range(0, len(pmc), 15):
        u = "https://eutils.ncbi.nlm.nih.gov/entrez/eutils/efetch.fcgi?db=pmc&retmode=xml&id=" + ",".join(pmc[k:k + 15])
        try: r = ET.fromstring(urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": "article-idea-scout/0.1"}), timeout=50).read())
        except Exception as e: err = f"request failed: {e}"; continue
        for a in r.iter("article"):
            doi = next((x.text.lower() for x in a.findall(".//front//article-id") if x.get("pub-id-type") == "doi"), None)
            t = text(a) if doi in want else ""
            if len(t.split()) > 500: (out / f"{want[doi]}.txt").write_text(t); got[want[doi]] = len(t.split())
    for i in ids:   # Europe PMC, where NCBI is blocked or returned nothing
        if i in got or not S[i].get("pmcid"): continue
        try: t = text(ET.fromstring(urllib.request.urlopen(urllib.request.Request(
            f"https://www.ebi.ac.uk/europepmc/webservices/rest/{S[i]['pmcid']}/fullTextXML", headers={"User-Agent": "article-idea-scout/0.1"}), timeout=30).read()))
        except Exception as e: err = err or f"Europe PMC: {e}"; continue
        if len(t.split()) > 500: (out / f"{i}.txt").write_text(t); got[i] = len(t.split())
    for i in ids: print(i, f"ok {got[i]} words" if i in got else f"NOT READ ({(err or 'no body returned') if S[i].get('pmcid') else 'no PMC copy'})")


if __name__ == "__main__":
    main(sys.argv[1], [int(x) for x in sys.argv[2:]])
