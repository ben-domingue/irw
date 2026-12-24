#!/usr/bin/env python3
# Source: https://plos.figshare.com/articles/dataset/_/5713255
# DOI: 10.1371/journal.pone.0189793
#   Feng Z, Yang M, Ma C, Jiang K, Lei Y, Huang W, et al. (2017). Driving anger and its relationships with type A
#   behavior patterns and trait anger: Differences between professional and non-professional drivers. PLoS ONE
#   12(12): e0189793. Data: S1 Supporting Information (10.1371/journal.pone.0189793.s001).
# License: CC BY 4.0 (PLOS ONE article and its figshare record)
# Data: S1 Supporting Information.xlsx, Sheet1, 232 drivers in China. One table: the 20 Driving Anger Scale items
#   the file carries (columns item1 ... item36, numbered as in the 36 items administered; the other 16 item
#   columns are not in the file), answered 1-5. `item` is the source column name.
# Covariates: age in years and years of driving (source columns in Chinese). The driver-type flag (0/1,
#   professional vs non-professional) has no value key in the file and is not carried.
# Not carried: penalty points, mileage, accidents, preferred speeds, factor and total scores, type A and trait
#   anger totals and their classifications.
# Screens: 0 straightliners; 1 repeated answer rows over the 20 items.
# PII: none; 0 text columns (53 numeric columns examined).
# Item text: not shipped -- codes only; the Driving Anger Scale is a third-party instrument (Deffenbacher et al.
#   1994), administered in Chinese.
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
URL = "https://ndownloader.figshare.com/files/10030489"
N_ROWS = 232
EXPECTED_DUP_ROWS = 1
EXPECTED_STRAIGHTLINERS = 0
ID_COL = None
BLOCKS = {}
PERMITTED = {}
RECODE = {}
COVS = {"年龄": ("cov_age", None), "驾龄": ("cov_driving_years", None)}
DERIVED = {}
NOT_CARRIED = {}


def load():
    d = pd.read_excel(io.BytesIO(get(URL)), sheet_name="Sheet1")
    items = [c for c in d.columns if re.fullmatch(r"item\d+", str(c))]
    assert len(items) == 20, items
    BLOCKS["feng_2017_driving_anger"] = items
    PERMITTED["feng_2017_driving_anger"] = [1, 2, 3, 4, 5]
    for c in d.columns:
        if c not in items and c not in COVS:
            NOT_CARRIED[c] = "driving record, derived score or classification"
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
