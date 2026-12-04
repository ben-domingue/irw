#!/usr/bin/env python3
# Source: https://figshare.com/articles/dataset/Digital_Competencies_as_Drivers_of_Economic_Empowerment_and_Disaster_Preparedness_Dataset_/30971317
# DOI: 10.6084/m9.figshare.30971317.v1 (data)
#   Talan (2025). Digital Competencies as Drivers of Economic Empowerment and Disaster Preparedness (Dataset)
#   [Data set]. figshare.
# License: CC BY 4.0 -- the DataCite record figshare minted for this DOI (rightsList cc-by-4.0); the figshare API's
#   own license field is empty for this item.
# Data: Digital literacy Himalayan dataset.xlsx: 295 respondents, coded columns, 1-5. No codebook or paper is
#   deposited and no paper was found; blocks follow the code prefixes. DL digital literacy, EE economic
#   empowerment and DP disaster preparedness are the constructs the title names; SM, RC and IS are kept under
#   their codes (their constructs are not stated anywhere).
# Covariates: none. D1-D6 (age, gender, education, occupation, income, location) are numeric codes with no value
#   labels in the deposit, so they are not carried.
# Screens: no whole-row duplicates; no straightliners. RespondentID (1-295, unique) is the id.
# PII: none.
# Item text: not shipped -- the deposit carries codes only.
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
URL = "https://ndownloader.figshare.com/files/60699901"
N_ROWS = 295
EXPECTED_DUP_ROWS = 0
EXPECTED_STRAIGHTLINERS = 0
ID_COL = "RespondentID"
PARTS = [("talan_2025_digital_literacy", "DL", 8), ("talan_2025_sm", "SM", 8), ("talan_2025_rc", "RC", 8),
         ("talan_2025_economic_empowerment", "EE", 10), ("talan_2025_disaster_preparedness", "DP", 12),
         ("talan_2025_is", "IS", 6)]
BLOCKS = {name: [f"{p}{i}" for i in range(1, n + 1)] for name, p, n in PARTS}
RANGES = {k: (1, 5) for k in BLOCKS}
COVS = {}
COV_FUNCS = {}
NOT_CARRIED = {c: "numeric code with no value labels in the deposit" for c in
               ["D1_Age", "D2_Gender", "D3_Education", "D4_Occupation", "D5_Income", "D6_Location"]}


def load(content):
    d = pd.read_excel(io.BytesIO(content), sheet_name="Sheet1")
    assert list(d.columns[7:]) == [c for v in BLOCKS.values() for c in v], list(d.columns[7:])
    return d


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
    # whole-row duplicates over the substantive columns, after the drops made in load()
    dups = int(d[items_all + list(COVS)].duplicated().sum())
    assert dups == EXPECTED_DUP_ROWS, ("whole-row duplicate submissions", dups)
    straight = int((d[items_all].apply(pd.to_numeric).nunique(axis=1) == 1).sum())
    assert straight == EXPECTED_STRAIGHTLINERS, ("straightliners", straight)
    if ID_COL:
        assert not d[ID_COL].isna().any() and not d[ID_COL].duplicated().any(), "duplicate ids"
        d["id"] = d[ID_COL]
    else:
        d["id"] = range(1, len(d) + 1)
    for src, cov in COVS.items():
        if cov in COV_FUNCS:
            d[cov] = d[src].map(COV_FUNCS[cov])
            assert d[cov].notna().sum() == d[src].notna().sum(), ("unmapped covariate value", cov,
                                                                   sorted(d.loc[d[cov].isna(), src].dropna().unique()))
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
        assert len(items) >= 2, (name, "single-item table")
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
