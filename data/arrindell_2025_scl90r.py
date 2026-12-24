#!/usr/bin/env python3
# Source: https://doi.org/10.5281/zenodo.15624475
# DOI: 10.5281/zenodo.15624475 (data)
#   Arrindell WA, Carmichael J, Espejo B (2025). Raw data set pertaining to 'Dimensional structure of the Symptom
#   Checklist-90-R: A network analysis with a combined clinical and community sample' [Data set]. Zenodo.
# License: CC BY 4.0
# Data: arrindell_2025_scl90r -- SCL-90-R, 90 items, 0 not at all to 4 very much. 2,069 Dutch-speaking adults: 1,395
#   psychiatric outpatients and 674 community members.
# Repeated records: 13 rows repeat all 90 answers of another row that endorses more than five points of symptoms, mostly on
#   neighbouring rows with the same age to six decimals. One copy of each is kept (2,056 people). Where the two copies
#   disagree on age, gender or diagnosis, that covariate is blanked, because the file cannot show which is right.
#   Rows with total 0 or 1 also coincide, as expected in the community sample, and stay.
# Covariates: age in whole years (the source gives decimals), gender, sample, DSM-IV group (outpatients; -999 is missing).
# PII: none. Item text: the file has no wording.
import io
import sys
from pathlib import Path

import pandas as pd
import numpy as np
import requests

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT))
from irw_validate._checks import run_qc  # noqa: E402

OUT = REPO_ROOT / "automated_finding" / "irw_output"
OUT.mkdir(parents=True, exist_ok=True)
URL = "https://zenodo.org/api/records/15624475/files/scl90networkdata.csv/content"
N_ROWS = 2069
# rows whose answers repeat an earlier row on every item of the battery, with at least MIN_DISTINCT different answers
REPEATS_DROPPED = 13
MIN_DISTINCT = 3


def rng(prefix, lo, hi, suffix=""):
    return [f"{prefix}{i}{suffix}" for i in range(lo, hi + 1)]


BLOCKS = {
    "arrindell_2025_scl90r": rng("SCL", 1, 90),
}
PERMITTED = {
    "arrindell_2025_scl90r": range(0, 5),
}
# cells outside the documented scale, or fractional because a mean was filled in for a missing answer
CELLS_DROPPED = {}
ITEMCOVS = []
# source column -> output column (cov_* unless it is a design column of the standard)
COVS = {'age': 'cov_age', 'gender': 'cov_gender', 'sample': 'cov_sample', 'dsm': 'cov_dsm_group'}
# source columns left out, and why; a trailing * matches a prefix
NOT_CARRIED = {'score*': 'subscale mean or sum'}


def fetch(url):
    r = requests.get(url, timeout=300, headers={"User-Agent": "irw-pipeline/1.0"})
    r.raise_for_status()
    return io.BytesIO(r.content)


def load():
    d = pd.read_csv(fetch(URL), sep=";", header=None, decimal=",", encoding="utf-8-sig")
    assert d.shape[1] == 120
    d.columns = ["age", "gender", "sample", "dsm"] + rng("SCL", 1, 90) + rng("score", 1, 26)
    d["age"] = np.floor(d["age"]).astype("Int64")
    d["gender"] = d["gender"].map({0: "female", 1: "male"})
    d["sample"] = d["sample"].map({0: "community", 1: "outpatient"})
    d["dsm"] = d["dsm"].map({1: "adjustment", 2: "anxiety", 3: "burnout", 4: "mood", 5: "other", 6: "post-traumatic stress",
                            7: "relational", 8: "somatic symptom"})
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
        same = d.duplicated(items_all, keep=False) & (d[items_all].nunique(axis=1) >= MIN_DISTINCT)
        for _, g in d[same].groupby(items_all):
            for c in ("age", "gender", "dsm"):
                if g[c].nunique(dropna=False) > 1:
                    print("blanked", c, "for repeated record", g.index.tolist())
                    d.loc[g.index, c] = None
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
