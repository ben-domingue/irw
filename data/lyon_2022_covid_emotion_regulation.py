#!/usr/bin/env python3
# Source: https://doi.org/10.48420/16940209.v2
# DOI: 10.48420/16940209.v2 (data)
#   Lyon K, Brown LJE, Juhasz G, Elliott R (2022). Data for "Emotion regulation strategies mediate the relationship between
#   personality and mental health during COVID-19" [Data set]. University of Manchester.
# License: CC BY 4.0
# Data: 210 University of Manchester students, June-July 2020. Items are named by position in the file.
#   lyon_2022_neo_facets -- 40 NEO-PI-R items, five facets of eight (competence, gregariousness, depression, assertiveness,
#     positive emotions, in repeating order), 0-4; not reversed (item 3 correlates -0.69 with the depression facet).
#   lyon_2022_covid_gad7 and lyon_2022_covid_phq9 -- reworded "Due to the impact of COVID-19 ...", 0-3.
#   lyon_2022_covid_cope -- 24 items, six COPE strategies of four, same rewording, 0-3.
# Filled-in values: the file holds the item mean, to two decimals, where an answer is missing; every fractional cell is
#   dropped. A mean that rounds to a whole number cannot be told apart.
# Covariates: age, and sex as coded, unlabelled. PII: none.
# Item text: not shipped; the wording is in the column headers (NEO-PI-R is a commercial instrument).
import io
import sys
from pathlib import Path

import pandas as pd
import requests

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT))
from irw_validate._checks import run_qc  # noqa: E402

OUT = REPO_ROOT / "automated_finding" / "irw_output"
OUT.mkdir(parents=True, exist_ok=True)
URL = "https://ndownloader.figshare.com/files/31337215"
N_ROWS = 210
# rows whose answers repeat an earlier row on every item of the battery, with at least MIN_DISTINCT different answers
REPEATS_DROPPED = None
MIN_DISTINCT = 4


def rng(prefix, lo, hi, suffix=""):
    return [f"{prefix}{i}{suffix}" for i in range(lo, hi + 1)]


PHQ = rng("phq_", 1, 9)
BLOCKS = {
    "lyon_2022_neo_facets": rng("neo_", 1, 40),
    "lyon_2022_covid_gad7": rng("gad_", 1, 7),
    "lyon_2022_covid_phq9": PHQ,
    "lyon_2022_covid_cope": rng("cope_", 1, 24),
}
PERMITTED = {
    "lyon_2022_neo_facets": range(0, 5),
    "lyon_2022_covid_gad7": range(0, 4),
    "lyon_2022_covid_phq9": range(0, 4),
    "lyon_2022_covid_cope": range(0, 4),
}
# cells outside the documented scale, or fractional because a mean was filled in for a missing answer
CELLS_DROPPED = {'lyon_2022_covid_cope': 29,
 'lyon_2022_covid_gad7': 12,
 'lyon_2022_covid_phq9': 12,
 'lyon_2022_neo_facets': 92}
ITEMCOVS = []
# source column -> output column (cov_* unless it is a design column of the standard)
COVS = {'age': 'cov_age', 'sex': 'cov_sex'}
# source columns left out, and why; a trailing * matches a prefix
NOT_CARRIED = {'ID': 'row number',
 'Date Started': 'date',
 'child_no': 'number of children',
 '*': 'stressors, totals and facet scores'}


def fetch(url):
    r = requests.get(url, timeout=300, headers={"User-Agent": "irw-pipeline/1.0"})
    r.raise_for_status()
    return io.BytesIO(r.content)


def load():
    d = pd.read_excel(fetch(URL), sheet_name=0)
    cols = [str(c).strip() for c in d.columns]
    covid = [i for i, c in enumerate(cols) if c.startswith("Due to the impact of COVID-19")]
    assert len(covid) == 40 and cols[5].startswith("I'm known for my prudence")
    names = rng("gad_", 1, 7) + PHQ + rng("cope_", 1, 24)
    assert "had thoughts that" in cols[covid[15]] and "try to grow" in cols[covid[16]]
    for i, n in zip(range(5, 45), rng("neo_", 1, 40)):
        cols[i] = n
    for i, n in zip(covid, names):
        cols[i] = n
    d.columns = cols
    return d


def explained(col):
    return any(col == k or (k.endswith("*") and col.startswith(k[:-1])) for k in NOT_CARRIED)


def main():
    d = load()
    assert len(d) == N_ROWS, len(d)
    items_all = [c for v in BLOCKS.values() for c in v]
    assert len(items_all) == len(set(items_all)), "item in two tables"
    left = [c for c in d.columns if c not in items_all and c not in COVS and c != "id" and not explained(c)]
    assert not left, ("source columns neither shipped nor explained", left)
    for c, why in NOT_CARRIED.items():
        print(f"not carried: {c!r} -- {why}")
    d[items_all] = d[items_all].apply(pd.to_numeric, errors="raise")
    if "id" not in d.columns:
        d["id"] = range(1, len(d) + 1)
    rep = d.duplicated(items_all) & (d[items_all].nunique(axis=1) >= MIN_DISTINCT)
    if REPEATS_DROPPED is not None:
        assert int(rep.sum()) == REPEATS_DROPPED, int(rep.sum())
        d = d[~rep].copy()
    d = d.rename(columns=COVS)
    covs = list(COVS.values())
    for name, items in BLOCKS.items():
        assert len(name) <= 40 and len(items) >= 3, name
        perm = PERMITTED[name]
        t = d[["id"] + covs + items].melt(id_vars=["id"] + covs, var_name="item", value_name="resp")
        t = t.dropna(subset=["resp"])
        bad = ~t["resp"].isin(perm)
        assert int(bad.sum()) == CELLS_DROPPED.get(name, 0), (name, int(bad.sum()), sorted(t.resp[bad].unique())[:9])
        t = t[~bad].copy()
        t["resp"] = t["resp"].astype(int)
        kept = [c for c in covs if t[c].notna().any()]  # a covariate may be empty in one sample of several
        t = t[["id", "item", "resp"] + kept + ITEMCOVS].sort_values(["id", "item"])
        assert t.id.nunique() >= 100, name
        fails = [c for c in run_qc(t, permitted_values=perm) if c.status == "fail"]
        assert not fails, (name, fails)
        t.to_csv(OUT / f"{name}.csv", index=False)
        print(name, len(t), t.id.nunique(), t.item.nunique())


if __name__ == "__main__":
    main()
