#!/usr/bin/env python3
# Source: https://doi.org/10.5281/zenodo.14583772
# DOI: 10.5281/zenodo.14583772 (data)
#   Morales J (2025). Nomophobia and self-esteem [Data set]. Zenodo.
# License: CC BY 4.0
# Data: 630 Peruvian secondary-school students, Spanish.
#   morales_2025_nmpq -- p10-p29, the 20 NMP-Q items, 1 totally disagree to 7 totally agree.
#   morales_2025_rses -- p30-p39, Rosenberg Self-Esteem Scale, 1 strongly disagree to 4 strongly agree. As answered:
#     items p31, p34, p37, p38 and p39 are negatively worded and are not reversed.
# Covariates: age, sex, school grade, perceived social class; labels from the file's "Leyenda" sheet.
# PII: none. Item text: not shipped; the Leyenda sheet cuts the wording off at about 60 characters.
# Screens: no row repeats another over the 30 items.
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
URL = "https://zenodo.org/api/records/14583772/files/Nomofobiadata%2031.12.24.xlsx/content"
N_ROWS = 630
# rows whose answers repeat an earlier row on every item of the battery, with at least MIN_DISTINCT different answers
REPEATS_DROPPED = 0
MIN_DISTINCT = 4


def rng(prefix, lo, hi, suffix=""):
    return [f"{prefix}{i}{suffix}" for i in range(lo, hi + 1)]


BLOCKS = {
    "morales_2025_nmpq": rng("p", 10, 29),
    "morales_2025_rses": rng("p", 30, 39),
}
PERMITTED = {
    "morales_2025_nmpq": range(1, 8),
    "morales_2025_rses": range(1, 5),
}
# cells outside the documented scale, or fractional because a mean was filled in for a missing answer
CELLS_DROPPED = {}
ITEMCOVS = []
# source column -> output column (cov_* unless it is a design column of the standard)
COVS = {'p1': 'cov_age', 'p2': 'cov_sex', 'p3': 'cov_grade', 'p5': 'cov_social_class'}
# source columns left out, and why; a trailing * matches a prefix
NOT_CARRIED = {'CODE': 'row number',
 'p4': 'family type',
 'p6': 'health insurance',
 'p7': 'owns a phone',
 'p8': 'permanent internet',
 'p9': 'main leisure activity'}


def fetch(url):
    r = requests.get(url, timeout=300, headers={"User-Agent": "irw-pipeline/1.0"})
    r.raise_for_status()
    return io.BytesIO(r.content)


def load():
    d = pd.read_excel(fetch(URL), sheet_name=0)
    d.columns = [str(c).strip() for c in d.columns]
    d["p2"] = d["p2"].map({1: "female", 2: "male"})
    d["p5"] = d["p5"].map({1: "upper", 2: "middle", 3: "lower"})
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
