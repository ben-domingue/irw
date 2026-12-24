#!/usr/bin/env python3
# Source: https://researchdata.up.ac.za/articles/dataset/_/26311141
# DOI: 10.25403/UPresearchdata.26311141 (data)
#   Yusuf A, Steyn A (2024). Raising cybersecurity awareness and behaviour among employees in South African higher
#   education institutions (HEIs) [Data set]. University of Pretoria. (Thesis record: hdl.handle.net/2263/97127.)
# License: CC BY 4.0 (University of Pretoria research data repository record and the DOI's DataCite record)
# Data: 283_Cleaned_Data_Actual_Employees_HEIs_March2024_Dataset.xlsx, 283 employees of South African higher
#   education institutions. Ten blocks answered 1-5, one table each, named in the deposit description: CA
#   cybersecurity awareness (5), ICP institutional cybersecurity policies (4), CEI cybersecurity experience (6),
#   ATT attitude (5), SN subjective norms (4), PBC perceived behavioural control (4), TA threat appraisal (4),
#   CRE response efficacy (3), CSE self-efficacy (4), CCB compliant behaviour (4). `item` is the source column name.
# Covariates: none. EDU (education, codes 2-7) has no value labels in the deposit and is not carried.
# Not carried: EDU, CAPOL (one policy-awareness question), and the ten block aggregates.
# Screens: 7 straightliners over the 43 items; 4 repeated answer rows.
# PII: none; 0 text columns (55 numeric columns examined).
# Item text: not shipped -- codes only; the questionnaire is in the thesis, not the deposit.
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
URL = "https://ndownloader.figshare.com/files/47749039"
N_ROWS = 283
EXPECTED_DUP_ROWS = 4
EXPECTED_STRAIGHTLINERS = 7
ID_COL = None
P = "yusuf_2024_cyber_"
PRE = {"CA": ("awareness", 5), "ICP": ("policies", 4), "CEI": ("experience", 6), "ATT": ("attitude", 5),
       "SN": ("subjective_norm", 4), "PBC": ("behavioral_control", 4), "TA": ("threat_appraisal", 4),
       "CRE": ("response_efficacy", 3), "CSE": ("self_efficacy", 4), "CCB": ("compliance", 4)}
BLOCKS = {P + n: [f"{p}{i}" for i in range(1, k + 1)] for p, (n, k) in PRE.items()}
PERMITTED = {k: [1, 2, 3, 4, 5] for k in BLOCKS}
RECODE = {}
COVS = {}
DERIVED = {}
NOT_CARRIED = {}


def load():
    d = pd.read_excel(io.BytesIO(get(URL)))
    items = {c for v in BLOCKS.values() for c in v}
    for c in d.columns:
        if c not in items:
            NOT_CARRIED[c] = "unlabelled background code, single question or block aggregate"
    return d




WAVE_COL = None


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
        assert not d[ID_COL].isna().any(), "missing ids"
        assert not d.duplicated([ID_COL] + ([WAVE_COL] if WAVE_COL else [])).any(), "duplicate ids"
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
    if WAVE_COL:
        d["wave"] = d[WAVE_COL].astype(int)
        covs = ["wave"] + covs
    used = set(items_all) | set(COVS) | set(NOT_CARRIED) | {ID_COL, WAVE_COL, "id", "wave"} | set(covs) | set(DERIVED)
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
