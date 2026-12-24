#!/usr/bin/env python3
# Source: https://plos.figshare.com/articles/dataset/_/6065846
# DOI: 10.1371/journal.pone.0195225
#   Brabcova D, Kohout J, Potuzak D, Benova B, Krsek P (2018). Psychometric properties of the Czech version of the
#   Stigma Scale of Epilepsy. PLoS ONE 13(3): e0195225. Data: S1 Dataset.
# License: CC BY 4.0 (PLOS ONE article and its figshare record)
# Data: S1 Dataset.xls, sheets "test" (207 students aged 15-18, none with epilepsy) and "retest" (169 of them,
#   3-6 months later). One table: the 23 items of the Stigma Scale of Epilepsy, answered 1-4; `wave` 1 = test,
#   2 = retest; `id` is the respondent number, the same in both sheets. `item` is "sse_" + the sheet's own item
#   label lower-cased (1, 2a-2d, 3a-3g, 4a-4g, 5a-5f as the file has them).
#   28 retest rows repeat the same respondent's test row in all 23 answers (respondents 95, 100, 101, 110, 112,
#   131 and every respondent from 186 to 207); the other 141 retest rows differ from the test row in 1 to 22
#   answers, typically 7-17. Those 28 retest rows are dropped; the test rows stay.
# Covariates: sex, age in years, whether the respondent knows someone with epilepsy.
# Not carried: school and class codes (test sheet only), subscale percentages, total and factor scores.
# Screens: 0 straightliners; 5 repeated answer rows over the 23 items (test and shipped retest rows together).
# PII: none; the text columns are sex, the Y/N flag and class labels (5 examined).
# Item text: not shipped -- codes only; the SSE is a third-party instrument (Fernandes et al.), Czech wording in S1 Text.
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
URL = "https://ndownloader.figshare.com/files/10923041"
N_ROWS = 348
EXPECTED_DUP_ROWS = 5
EXPECTED_STRAIGHTLINERS = 0
ID_COL = "rid"
WAVE_COL = "w"
LAB = ["1", "2a", "2b", "2c", "2d", "3a", "3b", "3f", "3d", "3c", "3g", "4a", "4b", "4c", "4d", "4e", "4f", "4g",
       "5a", "5b", "5c", "5f", "5e"]
ITEMS = ["sse_" + x for x in LAB]
BLOCKS = {"brabcova_2018_epilepsy_stigma": ITEMS}
PERMITTED = {"brabcova_2018_epilepsy_stigma": [1, 2, 3, 4]}
RECODE = {}
COVS = {"sex": ("cov_sex", {"M": "male", "F": "female"}), "age": ("cov_age", None),
        "knows": ("cov_knows_someone_with_epilepsy", {"Y": "yes", "N": "no"})}
DERIVED = {}
NOT_CARRIED = {}


def load():
    raw = get(URL)
    out = []
    for w, (sheet, first) in enumerate([("test", 7), ("retest", 5)], 1):
        x = pd.read_excel(io.BytesIO(raw), sheet_name=sheet, header=None)
        hdr = [str(v).strip().lower() for v in x.iloc[4, first:first + 23]]
        assert hdr == LAB, hdr
        x = x.iloc[6:]
        rid = pd.to_numeric(x[0].astype(str).str.strip().str.rstrip("."), errors="coerce")
        x = x[rid.notna()]
        t = x.iloc[:, first:first + 23].apply(pd.to_numeric, errors="raise")
        t.columns = ITEMS
        t["rid"] = rid[rid.notna()].astype(int).values
        t["sex"] = x[1].astype(str).str.strip()
        t["age"] = pd.to_numeric(x[2])
        t["knows"] = x[4].astype(str).str.strip()
        t["w"] = w
        out.append(t)
    assert [len(t) for t in out] == [207, 169], [len(t) for t in out]
    assert set(out[1].rid) <= set(out[0].rid)
    a = out[0].set_index("rid")[ITEMS]
    same = out[1].apply(lambda r: (a.loc[r["rid"]].values == r[ITEMS].values).all(), axis=1)
    print("retest rows identical to the respondent's own test row, dropped:", int(same.sum()),
          sorted(out[1].loc[same, "rid"]))
    assert int(same.sum()) == 28
    out[1] = out[1][~same]
    return pd.concat(out, ignore_index=True)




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
