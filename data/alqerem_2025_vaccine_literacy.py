#!/usr/bin/env python3
# Source: https://zenodo.org/records/16206724
# DOI: 10.5281/zenodo.16206724 (data)
#   Al-Qerem, W. (2025). vaccine literacy on influenza vaccination [Data set]. Zenodo.
# License: CC BY 4.0 (Zenodo record)
# Data: "train - Copy.sav", 402 rows (2 empty, dropped) of adults with asthma in Jordan (asthma control status and an
#   item on asthma symptoms), with SPSS labels. Three blocks, one table each: functional vaccine literacy (F1-F5) and
#   interactive-critical vaccine literacy (I1-I9), both 1-4 never..often (the HLVa-IT layout); attitudes to
#   vaccination (v1-v6, 1-5), where v4 and v5 carry reversed value labels (1 = strongly agree) and are kept as stored.
# Covariates: age, sex, education, monthly income, marital status, has children, influenza vaccination, asthma control.
# Screens: 0 straightliners; 4 repeated answer rows -- four pairs at distant rows, each all-1 on F and I with the same
#   mid-range attitude answers.
# PII: none (the id column repeats values; id is the row number).
# Item text: not shipped -- the English stems are the SPSS variable labels; cheap later.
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
URL = "https://zenodo.org/api/records/16206724/files/train%20-%20Copy.sav/content"
N_ROWS = 400
EXPECTED_DUP_ROWS = 4
EXPECTED_STRAIGHTLINERS = 0
ID_COL = None
P = "alqerem_2025_"
BLOCKS = {P + "vl_functional": [f"F{i}" for i in range(1, 6)], P + "vl_interactive": [f"I{i}" for i in range(1, 10)],
          P + "vaccine_attitudes": [f"v{i}" for i in range(1, 7)]}
PERMITTED = {P + "vl_functional": [1, 2, 3, 4], P + "vl_interactive": [1, 2, 3, 4],
             P + "vaccine_attitudes": [1, 2, 3, 4, 5]}
RECODE = {}
COVS = {"age": ("cov_age", None), "sex": ("cov_sex", {1: "female", 2: "male"}),
        "education": ("cov_education", {1: "elementary", 2: "high_school", 3: "university"}),
        "income": ("cov_income_jod", {1: "under_500", 2: "500_plus"}),
        "marital": ("cov_marital", {2: "other", 3: "married"}), "children": ("cov_children", {1: "no", 2: "yes"}),
        "Vaccine": ("cov_flu_vaccinated", {0: "no", 1: "yes"}),
        "CONTROL_STATUS": ("cov_asthma_control", {0: "well", 1: "partial", 2: "uncontrolled"})}
DERIVED = {c: "deposit score" for c in ["f1_literacy", "I_literacy", "Vaccination_score", "Attitude", "VL"]}
NOT_CARRIED = {"Timestamp": "submission time", "id": "repeats values; row number used",
               "diagnosed": "time since diagnosis, mixed years and calendar years",
               "EQ5Dindex": "EQ-5D index (derived)", "Tetanus": "vaccination history", "COVID19": "vaccination history",
               "Pneumoccal": "vaccination history"}


def read_sav(url):
    import tempfile
    import pyreadstat
    with tempfile.NamedTemporaryFile(suffix=".sav") as f:
        f.write(get(url))
        f.flush()
        d, _ = pyreadstat.read_sav(f.name)
    return d


def load():
    d = read_sav(URL)
    d = d.rename(columns={d.columns[2]: "age", d.columns[3]: "diagnosed"})
    items = [c for v in BLOCKS.values() for c in v]
    d = d[d[items].notna().any(axis=1)].reset_index(drop=True)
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
