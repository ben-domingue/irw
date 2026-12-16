#!/usr/bin/env python3
# Source: https://zenodo.org/records/20140710
# DOI: 10.5281/zenodo.20140710 (data)
#   Cassandra, C., Baihaqi, R. A., & Salman, B. (2026). The Impact of Artificial Intelligence Tools Utilization on
#   Student Satisfaction in Case Study-Based Learning [Data set]. Zenodo.
# License: CC BY 4.0 (Zenodo record)
# Data: "Dataset 250.csv", 250 Indonesian students, items on 1-6 (the SmartPLS-retained items; PEOU1 is absent in the
#   file). Shipped, one table each: perceived usefulness (PU, 4), perceived ease of use (PEOU, 3), behavioural
#   intention (BI, 4), student satisfaction (SS, 4). Left out: CQ and PE (three items each), abbreviations not
#   defined in the deposit.
# Covariates: none in the file.
# Screens: 20 straightliners over the shipped items; 18 repeated answer rows, all uniform strings but one (rows 182
#   and 184 give the same varied answers).
# PII: none.
# Item text: not shipped -- the deposit holds codes only.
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
URL = "https://zenodo.org/api/records/20140710/files/Dataset%20250.csv/content"
N_ROWS = 250
EXPECTED_DUP_ROWS = 18
EXPECTED_STRAIGHTLINERS = 20
ID_COL = None
P = "cassandra_2026_"
BLOCKS = {P + "usefulness": ["PU1", "PU2", "PU3", "PU4"], P + "ease_of_use": ["PEOU2", "PEOU3", "PEOU4"],
          P + "intention": ["BI1", "BI2", "BI3", "BI4"], P + "satisfaction": ["SS1", "SS2", "SS3", "SS4"]}
PERMITTED = {k: [1, 2, 3, 4, 5, 6] for k in BLOCKS}
RECODE = {}
COVS = {}
DERIVED = {}
NOT_CARRIED = {c: "abbreviation not defined in the deposit" for c in ["CQ1", "CQ3", "CQ4", "PE2", "PE3", "PE4"]}


def load():
    d = pd.read_csv(io.BytesIO(get(URL)), encoding="utf-8-sig")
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
