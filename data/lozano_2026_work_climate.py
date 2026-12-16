#!/usr/bin/env python3
# Source: https://zenodo.org/records/24957529
# DOI: 10.5281/zenodo.24957529 (data)
#   Lozano-Lozano, J. A., Chacon-Moscoso, S., Sanduvete-Chaves, S., & Holgado-Tello, F. P. (2026). Measurement
#   invariance of the Work Climate Scale for Emergency Health Services (abridged version) among emergency department
#   professionals in Chile and Spain [Data set]. Zenodo.
# License: CC BY 4.0 (Zenodo record)
# Data: "DATA.csv", 603 emergency department professionals (Chile 296, Spain 307), 24 work-climate items I1-I24 on
#   1-5 in four dimensions (work satisfaction I1-I4, productivity/achievement of aims I5-I16, interpersonal
#   relationships I17-I20, performance at work I21-I24); one table. The authors' script merges category 1 into 2
#   for I2, I3 and I21 before modelling; the table keeps the answers as given. Codes for country, gender, profession
#   and contract are from the deposited R script ("code .txt").
# Covariates: country, age, gender, profession, years in profession, years in current department, contract.
# Screens: 6 rows repeat the row directly above them on all 24 items and on age, gender and profession (five
#   runs, rows 29-30, 54, 69, 336, 363 of DATA.csv, counting from 0); they are dropped as repeat submissions, leaving
#   597. After that, 2 straightliners (both answering 5 throughout, so also 1 repeated row) and
#   1 more repeated row (row 4 repeats row 3, a near-straight pattern, with a different age and gender); examined,
#   kept and pinned.
# PII: none.
# Item text: not shipped -- the deposit holds codes only.
import io
import json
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
URL = "https://zenodo.org/api/records/24957529/files/DATA.csv/content"
N_ROWS = 597
EXPECTED_DUP_ROWS = 2
EXPECTED_STRAIGHTLINERS = 2
ID_COL = None
BLOCKS = {"lozano_2026_work_climate": [f"I{i}" for i in range(1, 25)]}
PERMITTED = {k: [1, 2, 3, 4, 5] for k in BLOCKS}
RECODE = {}
COVS = {"Pais": ("cov_country", {1: "Chile", 2: "Spain"}), "Age": ("cov_age", None),
        "Gender": ("cov_gender", {1: "male", 2: "female"}),
        "Profession": ("cov_profession", {1: "physician", 2: "nurse", 3: "emergency technician",
                                          4: "administrative personnel", 5: "service assistant",
                                          6: "security personnel"}),
        "TWProfession": ("cov_years_in_profession", None), "TWClinic": ("cov_years_in_department", None),
        # the authors' script folds code 5 into 1 (permanent)
        "Contract": ("cov_contract", {1: "permanent", 2: "temporary full time", 3: "temporary part time",
                                      4: "trainee", 5: "permanent"})}
DERIVED = {}
NOT_CARRIED = {"OI41": "single overall work-climate item (criterion, not part of the scale)"}


def load():
    d = pd.read_csv(io.BytesIO(get(URL)))
    assert len(d) == 603
    k = d[BLOCKS["lozano_2026_work_climate"] + ["Age", "Gender", "Profession"]]
    repeat = (k == k.shift()).all(axis=1)
    assert repeat.sum() == 6, repeat.sum()
    return d[~repeat].reset_index(drop=True)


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
