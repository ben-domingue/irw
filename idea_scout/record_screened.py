"""Record this run's Pass 1 verdicts in seen_dois.csv.
Usage: python record_screened.py <run folder>
Reads <run folder>/verdicts.txt, one line per article: id|keep, drop or family|short reason.
Refuses to write anything unless every article that had an abstract has exactly one verdict."""
import csv, json, sys
from pathlib import Path

HERE = Path(__file__).parent
FIELDS = ["doi", "run_date", "verdict", "reason"]


def merge(articles, lines, run_date):
    V = {}
    for l in filter(str.strip, lines):
        i, v, why = (x.strip() for x in l.split("|", 2)); i = int(i)
        if v not in ("keep", "drop", "family") or not why: raise ValueError(f"bad verdict line: {l}")
        if i in V: raise ValueError(f"two verdicts for {i}")
        V[i] = (v, why)
    ids = {a["id"] for a in articles}
    if ids != set(V): raise ValueError(f"no verdict for {sorted(ids - set(V))}; unknown ids {sorted(set(V) - ids)}")
    return [dict(doi=a["doi"], run_date=run_date, verdict=V[a["id"]][0], reason=V[a["id"]][1]) for a in articles]


def main(run):
    run = Path(run); path = HERE / "seen_dois.csv"
    old = list(csv.DictReader(open(path, newline=""))) if path.exists() else []
    have = {r["doi"] for r in old}
    new = [r for r in merge(json.loads((run / "articles.json").read_text()), (run / "verdicts.txt").read_text().splitlines(), run.name) if r["doi"] not in have]
    with open(path, "w", newline="") as f:
        w = csv.DictWriter(f, FIELDS); w.writeheader(); w.writerows(old + new)
    print({v: sum(r["verdict"] == v for r in new) for v in ("keep", "drop", "family")}, "added;", len(old) + len(new), "total")


if __name__ == "__main__":
    main(sys.argv[1])
