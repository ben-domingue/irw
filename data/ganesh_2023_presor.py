#!/usr/bin/env python3
# Source: https://zenodo.org/records/8328470
# DOI: 10.5281/zenodo.8328470 (data)
#   Sunder Raju Ganesh (2023). Corporate Social Responsibility & Students' Perceptions: Evidence from Indian Higher
#   Education Institutions [Data set]. Zenodo.
# License: CC BY 4.0 (Zenodo record)
# Data: Data File .csv (codes P1-P16) and Raw Data File.csv (the same 247 students with the sixteen statements as
#   headers and text demographics); the script asserts the two agree cell for cell and takes `item` from the coded
#   file. The statements are the PRESOR (Perceived Role of Ethics and Social Responsibility; Singhapakdi et al.
#   1996), first "Being ethical and socially responsible is the most important thing a firm can do", last "If the
#   stockholders are unhappy, nothing else matters"; nine-point agreement scale, 1-9. _index (runs to 272) is the
#   respondent id. One repeat submission dropped (two consecutive rows, identical items and demographics).
# Covariates: gender, age band, civil status, academic degree, employment status, from the raw file's text.
# Screens: whole-row duplicates over items + covariates pinned below; no timestamp column.
# PII: none.
# Item text: not shipped -- the PRESOR is a published third-party instrument (Singhapakdi et al. 1996); stems are
#   the raw file's headers.
import io
import re
import sys
from pathlib import Path

import pandas as pd
import requests

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT))
from irw_validate._checks import run_qc  # noqa: E402

OUT = REPO_ROOT / "automated_finding" / "irw_output"
OUT.mkdir(parents=True, exist_ok=True)
UA = {"User-Agent": "irw-pipeline/1.0"}
URL = "https://zenodo.org/api/records/8328470/files/Data%20File%20.csv/content"
RAW_URL = "https://zenodo.org/api/records/8328470/files/Raw%20Data%20File.csv/content"
N_ROWS = 246
EXPECTED_DUP_ROWS = 0
ID_COL = "_index"
BLOCKS = {"ganesh_2023_presor": [f"P{i}" for i in range(1, 17)]}
RANGES = {"ganesh_2023_presor": (1, 9)}
COVS = {"Gender": "cov_gender", "Age": "cov_age_group", "Civil Status": "cov_civil_status",
        "Academic Degree": "cov_academic_degree", "Employment Status": "cov_employment_status"}
COV_FUNCS = {}
NOT_CARRIED = {}


def load(content):
    d = pd.read_csv(io.BytesIO(content))
    d.columns = [str(c).strip() for c in d.columns]
    raw = pd.read_csv(io.BytesIO(get(RAW_URL)))
    raw.columns = [str(c).strip() for c in raw.columns]
    assert (raw["_index"].values == d["_index"].values).all()
    stems = list(raw.columns[5:21])
    assert len(stems) == 16 and stems[0].startswith("Being ethical") and stems[-1].startswith("If the stockholders")
    for i, s in enumerate(stems, 1):  # coded file P1..P16 = the raw file's sixteen statements, in order
        assert (raw[s].values == d[f"P{i}"].values).all(), s
    for c in COVS:  # text labels from the raw file in place of the coded file's numbers
        d[c] = raw[c]
    # _index 255 and 256 (file rows 233-234) are the same varied 16-item pattern with the same demographics, one
    # after the other: a repeat submission. Keep the first.
    rep = d[d.duplicated([f"P{i}" for i in range(1, 17)] + list(COVS), keep=False)]
    assert len(rep) == 2 and rep.index[1] - rep.index[0] == 1, rep["_index"].tolist()
    return d.drop(index=rep.index[1]).reset_index(drop=True)



def get(url):
    r = requests.get(url, timeout=300, headers=UA)
    r.raise_for_status()
    return r.content


def slug(v):
    """lower-case snake form of a text covariate value"""
    return v if pd.isna(v) else re.sub(r"[^0-9a-z]+", "_", str(v).strip().lower()).strip("_")


def main():
    d = load(get(URL))
    assert len(d) == N_ROWS, len(d)
    items_all = [c for v in BLOCKS.values() for c in v]
    assert len(items_all) == len(set(items_all)), "item in two tables"
    # whole-row duplicate submissions, over the substantive columns (items + covariate sources)
    dups = int(d[items_all + list(COVS)].duplicated().sum())
    assert dups == EXPECTED_DUP_ROWS, ("whole-row duplicate submissions", dups)
    if ID_COL:
        assert not d[ID_COL].isna().any() and not d[ID_COL].duplicated().any(), "duplicate ids"
        d["id"] = d[ID_COL]
    else:
        d["id"] = range(1, len(d) + 1)
    for src, cov in COVS.items():
        if cov in COV_FUNCS:
            d[cov] = d[src].map(COV_FUNCS[cov])
        elif pd.api.types.is_numeric_dtype(d[src]):
            d[cov] = d[src]
        else:
            d[cov] = d[src].map(slug)
    covs = list(COVS.values())
    used = set(items_all) | set(COVS) | set(NOT_CARRIED) | {ID_COL, "id"} | set(covs)
    unbalanced = [c for c in d.columns if c not in used]
    assert not unbalanced, ("source columns neither shipped nor explained", unbalanced)
    shipped = set()
    total = 0
    for name, items in BLOCKS.items():
        assert len(name) <= 40 and name not in shipped, name
        assert all(c in d for c in items), [c for c in items if c not in d]
        lo, hi = RANGES[name]
        t = d[["id"] + covs + items].melt(id_vars=["id"] + covs, var_name="item", value_name="resp")
        t["resp"] = pd.to_numeric(t["resp"], errors="raise")
        t = t.dropna(subset=["resp"])
        assert t["resp"].between(lo, hi).all(), (name, sorted(t.resp.unique()))
        assert (t["resp"] % 1 == 0).all(), (name, "non-integer resp")
        t["resp"] = t["resp"].astype(int)
        t = t[["id", "item", "resp"] + covs].sort_values(["id", "item"])
        fails = [c for c in run_qc(t, permitted_values=range(lo, hi + 1)) if c.status == "fail"]
        assert not fails, (name, fails)
        shipped.add(name)
        t.to_csv(OUT / f"{name}.csv", index=False)
        total += len(t)
        print(name, len(t), t.id.nunique(), t.item.nunique())
    print("total responses", total)


if __name__ == "__main__":
    main()
