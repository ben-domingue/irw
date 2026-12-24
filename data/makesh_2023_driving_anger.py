#!/usr/bin/env python3
# Source: https://figshare.com/articles/dataset/_/24156321
# DOI: 10.6084/m9.figshare.24156321 (data)
#   Makesh L (2023). DRIVING ANGER EXPRESSION, FORGIVENESS, EMPATHY [Data set]. figshare.
# License: CC BY 4.0 (DataCite record of the DOI; the figshare API returned an empty licence field on 2026-12-23)
# Data: WORKABLE DATA.xlsx, 310 drivers aged 20-35 in India. The workbook keeps each instrument on its own sheet,
#   in the same row order (each sheet's total column equals the matching column of sheet FINAL for all 310 rows).
#   Four tables:
#   makesh_2023_driving_anger -- sheet DA, 14 items, 1-5 (Driving Anger Scale short form); `item` da_NN, NN the
#     sheet's own column number.
#   makesh_2023_anger_expression -- sheet DAX, 25 items, 1-4 (Driving Anger Expression Inventory items).
#   makesh_2023_forgiveness -- sheet F, 18 items, 1-7 (Heartland Forgiveness Scale).
#   makesh_2023_empathy -- sheet EMPATHY, 20 items, 1-5 (Basic Empathy Scale).
#   For the last three `item` is dax_NN / hfs_NN / bes_NN by column position: the DAX headers are short tags, two of
#   them identical ("worth"), and the F and EMPATHY headers are the full statements.
#   Responses ship as stored. On sheets F and EMPATHY the negatively worded statements correlate POSITIVELY with
#   the positively worded ones (mean r .18 and .27), so they appear to be stored already reverse-scored; the
#   workbook does not say so. The negatively worded columns are hfs_02, 04, 06, 07, 09, 11, 13, 15, 17 and
#   bes_01-08, 13, 18-20 by the instruments' published keys.
# Covariates: age in years (sheet OTHER DEMOGRAPHICS, same row order: its gender column equals FINAL's on all rows).
# Not carried: gender (codes 1/2, no key), driving experience, days driven per week, locality and vehicle codes,
#   subscale and total scores.
# Screens: 0 straightliners over the 77 items; 0 repeated answer rows; no row within 2 answers of another.
# PII: none; 0 text columns.
# Item text: not shipped -- the F and EMPATHY headers are the stems, but all four are named third-party instruments
#   (DAS, DAX: Deffenbacher; HFS: Thompson et al. 2005; BES: Jolliffe & Farrington 2006).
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
URL = "https://ndownloader.figshare.com/files/42384987"
N_ROWS = 310
EXPECTED_DUP_ROWS = 0
EXPECTED_STRAIGHTLINERS = 0
ID_COL = None
P = "makesh_2023_"
SHEETS = {"DA": ("driving_anger", "da", 14, 5, "DA"), "DAX": ("anger_expression", "dax", 25, 4, "DAX"),
          "F": ("forgiveness", "hfs", 18, 7, "FORGIVENESS"), "EMPATHY": ("empathy", "bes", 20, 5, "EMPATHY")}
BLOCKS = {P + n: [f"{p}_{i:02d}" for i in range(1, k + 1)] for n, p, k, _, _ in SHEETS.values()}
PERMITTED = {P + n: list(range(1, top + 1)) for n, _, _, top, _ in SHEETS.values()}
RECODE = {}
COVS = {"Age": ("cov_age", None)}
DERIVED = {}
NOT_CARRIED = {}


def load():
    S = pd.read_excel(io.BytesIO(get(URL)), sheet_name=None)
    fin = S["FINAL"]
    parts = []
    for sh, (n, p, k, _, tot) in SHEETS.items():
        x = S[sh]
        assert x.shape == (310, k + 1), (sh, x.shape)
        assert (x.iloc[:, -1].values == fin[tot].values).all(), sh
        if sh == "DA":
            assert list(x.columns[:k]) == list(range(1, k + 1))
        t = x.iloc[:, :k].copy()
        t.columns = BLOCKS[P + n]
        parts.append(t)
    dem = S["OTHER DEMOGRAPHICS"]
    assert (dem["Gender"].values == fin["GENDER"].values).all()
    parts.append(dem[["Age"]])
    for c in list(fin.columns) + [c for c in dem.columns if c != "Age"]:
        NOT_CARRIED[c] = "unlabelled background code, subscale score or total"
    return pd.concat(parts, axis=1)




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
