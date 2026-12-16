#!/usr/bin/env python3
# Source: https://zenodo.org/records/24710364
# DOI: 10.5281/zenodo.24710364 (data)
#   Amelia, K. A. (2026). Underlying Data - Organizational Culture, Teacher Spirituality, and Ignatian Pedagogy
#   [Data set]. Zenodo.
# License: CC BY 4.0 (Zenodo record)
# Data: "31 Dimension Data.xlsx", sheet Raw_Original: 154 Indonesian teachers in Ignatian (Jesuit) schools x 78 items on
#   1-5. Six instruments, one table each, named in "Data Requirement.xlsx": Ignatian reflective pedagogical competence
#   (X1, 15), teacher spirituality (X2, 10), training needs and readiness (Y, 15), school culture (Z1, 10), teacher work
#   motivation (Z2, 16), teacher interpersonal skills (Z3, 12).
# Covariates: none in the file.
# Screens: 3 straightliners; 4 repeated answer rows: one uniform; rows 65, 66, 67 and 69 (adjacent respondent codes
#   PS065-PS069) give the same mostly-5 answers across all 78 items. Kept, as with earlier adjacent repeats; the
#   count is pinned.
#   X2.10 holds the letter "y" once, set missing.
# PII: none (Respondent_ID is a study code, replaced by the row number).
# Item text: not shipped -- the Indonesian statements are the headers of "Data Requirement.xlsx"; cheap later.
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
UA = {"User-Agent": "irw-pipeline/1.0"}
URL = "https://zenodo.org/api/records/24710364/files/31%20Dimension%20Data.xlsx/content"
N_ROWS = 154
EXPECTED_DUP_ROWS = 4
EXPECTED_STRAIGHTLINERS = 3
ID_COL = None
P = "amelia_2026_"
PARTS = [("X1", "ignatian_pedagogy", 15), ("X2", "teacher_spirituality", 10), ("Y", "training_needs", 15),
         ("Z1", "school_culture", 10), ("Z2", "work_motivation", 16), ("Z3", "interpersonal_skills", 12)]
BLOCKS = {P + name: [f"{p}.{i}" for i in range(1, n + 1)] for p, name, n in PARTS}
PERMITTED = {k: [1, 2, 3, 4, 5] for k in BLOCKS}
RECODE = {}
COVS = {}
DERIVED = {}
NOT_CARRIED = {"Respondent_ID": "study code (PS001..), replaced by the row number"}


def load():
    d = pd.read_excel(io.BytesIO(get(URL)), sheet_name="Raw_Original")
    assert (d["X2.10"].astype(str) == "y").sum() == 1
    d["X2.10"] = pd.to_numeric(d["X2.10"], errors="coerce")
    return d


def get(url):
    r = requests.get(url, timeout=300, headers=UA)
    r.raise_for_status()
    return r.content


def main():
    d = load()
    assert len(d) == N_ROWS, len(d)
    items_all = [c for v in BLOCKS.values() for c in v]
    assert len(items_all) == len(set(items_all)), "item in two tables"
    num = d[items_all].apply(pd.to_numeric, errors="raise")
    # whole-row duplicates over the item columns; every one was examined (see header)
    dups = int(num.duplicated().sum())
    assert dups == EXPECTED_DUP_ROWS, ("repeated answer rows", dups)
    straight = int((num.nunique(axis=1) == 1).sum())
    assert straight == EXPECTED_STRAIGHTLINERS, ("straightliners", straight)
    if ID_COL:
        assert not d[ID_COL].isna().any() and not d[ID_COL].duplicated().any(), "duplicate ids"
        d["id"] = d[ID_COL].astype(int)
    else:
        d["id"] = range(1, len(d) + 1)
    covs = []
    for src, (cov, mapping) in COVS.items():
        if mapping is None:
            d[cov] = d[src]
        else:
            d[cov] = d[src].map(mapping)
            assert d[cov].notna().sum() == d[src].notna().sum(), ("unmapped covariate value", cov,
                                                                   sorted(d.loc[d[cov].isna(), src].dropna().unique()))
        covs.append(cov)
    used = set(items_all) | set(COVS) | set(NOT_CARRIED) | {ID_COL, "id"} | set(covs) | set(DERIVED)
    unbalanced = [c for c in d.columns if c not in used]
    assert not unbalanced, ("source columns neither shipped nor explained", unbalanced)
    for c, why in NOT_CARRIED.items():
        print(f"not carried: {c!r} -- {why}")
    shipped = set()
    total = 0
    for name, items in BLOCKS.items():
        assert len(name) <= 40 and name not in shipped, name
        assert len(items) >= 3, (name, "fewer than three items")
        perm = PERMITTED[name]
        t = d[["id"] + covs + items].melt(id_vars=["id"] + covs, var_name="item", value_name="resp")
        t["resp"] = pd.to_numeric(t["resp"], errors="raise")
        t = t.dropna(subset=["resp"])
        if name in RECODE:
            t["resp"] = t["resp"].map(RECODE[name])
            assert t["resp"].notna().all(), (name, "unmapped response")
        assert t["resp"].isin(perm).all(), (name, sorted(t.resp.unique()))
        t["resp"] = t["resp"].astype(int)
        t = t[["id", "item", "resp"] + covs].sort_values(["id", "item"])
        fails = [c for c in run_qc(t, permitted_values=perm) if c.status == "fail"]
        assert not fails, (name, fails)
        shipped.add(name)
        t.to_csv(OUT / f"{name}.csv", index=False)
        total += len(t)
        print(name, len(t), t.id.nunique(), t.item.nunique())
    print("total responses", total)


if __name__ == "__main__":
    main()
