#!/usr/bin/env python3
# Source: https://zenodo.org/records/4983978 (Dryad deposit 10.5061/dryad.ds946, mirrored on Zenodo)
# DOI: 10.1136/bmjopen-2017-016977
#   Tarling M, Jones A, Murrells T, McCutcheon H (2017). Comparing safety climate for nurses working in operating
#   theatres, critical care and ward areas in the UK: a mixed methods study. BMJ Open 7(10): e016977.
#   Data: 10.5061/dryad.ds946.
# License: CC0 1.0 (Dryad)
# Data: Tarling_SCQ_RawData.xlsx, 310 registered nurses in acute hospital settings (the last two sheet rows are a
#   blank and a stray partial row with no participant number; dropped). One table: the 43 items of the Safety
#   Climate Questionnaire, 1 = strongly disagree to 5 = strongly agree. `item` is scq_NN, NN the questionnaire item
#   number in the column header.
#   The 18 negatively worded items (header prefix "Neg": 6, 7, 16, 17, 19-25, 27, 28, 30, 32, 35, 39, 43) are
#   stored ALREADY reverse-scored (6 minus the answer), as the deposit's readme states. They ship as stored.
# Covariates: years qualified.
# Not carried: Band, Specialism (codes 1-6, no key in the deposit), years in post and in specialism, two 0/1
#   training flags with no key.
# Screens: 0 straightliners; 1 repeated answer rows over the 43 items.
# PII: none; 0 text columns (51 numeric columns examined).
# Item text: not shipped -- codes only; the item wording is in the article's supplementary file (SCQ, a third-party
#   instrument).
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
URL = "https://zenodo.org/api/records/4983978/files/Tarling_SCQ_RawData.xlsx/content"
N_ROWS = 310
EXPECTED_DUP_ROWS = 1
EXPECTED_STRAIGHTLINERS = 0
ID_COL = "Sub"
ITEMS = [f"scq_{i:02d}" for i in range(1, 44)]
BLOCKS = {"tarling_2017_safety_climate": ITEMS}
PERMITTED = {"tarling_2017_safety_climate": [1, 2, 3, 4, 5]}
RECODE = {}
COVS = {"Yrs qualified": ("cov_years_qualified", None)}
DERIVED = {}
NOT_CARRIED = {}
NEG = [6, 7, 16, 17, 19, 20, 21, 22, 23, 24, 25, 27, 28, 30, 32, 35, 39, 43]


def load():
    d = pd.read_excel(io.BytesIO(get(URL)), sheet_name="Sheet1")
    d = d[d["Sub"].notna()].reset_index(drop=True)
    ren = {}
    for c in d.columns[1:44]:
        n = int(re.search(r"\d+", str(c)).group())
        assert ("Neg" in str(c)) == (n in NEG), c
        ren[c] = f"scq_{n:02d}"
    assert sorted(ren.values()) == ITEMS
    d = d.rename(columns=ren)
    for c in d.columns:
        if c not in ITEMS and c not in COVS and c != "Sub":
            NOT_CARRIED[c] = "background code without a key, or tenure"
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
