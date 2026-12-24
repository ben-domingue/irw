"""Covariance family (irw_cov, source = "cov"): study matrices from a
meta-analytic SEM of entrepreneurial-adaptive leadership and venture performance.

Source: Tirta, R. P., Suwatno, Ahman, E., & Askolani (2026). Data, code, and
codebook for: Leading for uncertainty, but not under it. Zenodo,
https://doi.org/10.5281/zenodo.24546480 (CC BY 4.0). Files used, from
masem_data_code.zip: data/extraction/{studies,samples,variables,correlations}.csv.
The codebook says the numbers "were copied exactly as printed in the article".

Built: samples whose correlations the depositors took from a correlation matrix
(correlation_source), that measure at least three constructs, each with a single
variable, and have every pair. Not built (see held.csv):
- Fornell-Larcker tables (90 samples): latent-variable correlations, model output.
- samples with several variables for one construct: the deposit combines them by
  a composite formula, so a construct matrix would not be as published.
- samples with two constructs, and one coded from text.
The corrected correlations in data/analysis/ are not used.

Variables are the depositors' seven construct codes; `original_name` of each
study's variable is kept in records.json. `rel` rows hold the reliability the
article reports (composite reliability preferred, then alpha).

Modification (2026-12-24): pivoted from pairwise rows to the long lower-triangle
layout in data/covariance/README.md, one group per sample. Values unchanged.

Usage: python3 data/covariance/zenodo_tirta2026_leadership.py <out dir>
"""
import csv
import io
import json
import sys
import urllib.request
import zipfile
from collections import defaultdict
from pathlib import Path

URL = "https://zenodo.org/api/records/24546480/files/masem_data_code.zip/content"
TABLE = "tirta_2026_leadership7"
ORDER = ["LEAD", "TFL", "SF", "INNOV", "DC", "KNOW", "PERF"]
EXPECTED = 17


def main(out):
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    req = urllib.request.Request(URL, headers={"User-Agent": "irw-cov-build"})
    with urllib.request.urlopen(req, timeout=300) as r:
        z = zipfile.ZipFile(io.BytesIO(r.read()))

    def read(name):
        raw = z.read(f"masem_data_code/data/extraction/{name}.csv").decode("utf-8-sig")
        return list(csv.DictReader(io.StringIO(raw)))

    studies = {r["study_id"]: r for r in read("studies")}
    variables, cors = defaultdict(list), defaultdict(list)
    for r in read("variables"):
        variables[r["sample_id"]].append(r)
    for r in read("correlations"):
        cors[r["sample_id"]].append(r)
    long, records = [], []
    for s in read("samples"):
        sid = s["sample_id"]
        vs = variables[sid]
        constructs = [v["construct"] for v in vs]
        if (s["correlation_source"] != "correlation matrix" or len(vs) < 3
                or len(set(constructs)) != len(vs)):
            continue
        of = {v["construct"]: v for v in vs}
        name = {v["variable_id"]: v["construct"] for v in vs}
        r_of = {}
        for c in cors[sid]:
            k = frozenset((name[c["variable_a"]], name[c["variable_b"]]))
            if len(k) != 2 or k in r_of or c["n"] != s["n"]:
                raise SystemExit(f"{sid}: bad pair {c}")
            r_of[k] = c["r"]
        v = [c for c in ORDER if c in of]
        if len(r_of) != len(v) * (len(v) - 1) // 2:
            raise SystemExit(f"{sid}: {len(r_of)} pairs for {len(v)} constructs")
        st = studies[s["study_id"]]
        group = f"{sid}: {st['authors'].split(';')[0].strip().rstrip('.')} ({st['year']})"
        n = int(s["n"])
        for a, i in enumerate(v):
            for j in v[:a + 1]:
                long.append({"stat": "cor", "var1": i, "var2": j,
                             "value": "1" if i == j else r_of[frozenset((i, j))],
                             "n": n, "group": group})
        for i in v:
            rel = of[i]["reliability"]
            if rel and 0 < float(rel) <= 1:
                long.append({"stat": "rel", "var1": i, "var2": "", "value": rel, "n": n, "group": group})
        records.append({"group": group, "n_obs": n, "vars": v, "sample": s, "study": st,
                        "names": {i: of[i]["original_name"] for i in v},
                        "rel_type": {i: of[i]["reliability_type"] for i in v}})
    if len(records) != EXPECTED:
        raise SystemExit(f"{len(records)} samples, expected {EXPECTED}")
    with open(out / f"{TABLE}.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=["stat", "var1", "var2", "value", "n", "group"])
        w.writeheader()
        w.writerows(long)
    (out / "records.json").write_text(json.dumps(records, indent=1, ensure_ascii=False))
    print(f"wrote {TABLE}.csv: {len(records)} samples")


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit("usage: python3 zenodo_tirta2026_leadership.py <out dir>")
    main(sys.argv[1])
