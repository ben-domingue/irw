#!/usr/bin/env python3
# Source: https://zenodo.org/records/5745575
# DOI: 10.5281/zenodo.5745575
# Woodall, T. (2021). Big Five Inventory scores for University Students with relevant item scores reversed [Data set]. Zenodo. https://doi.org/10.5281/zenodo.5745575
# Data: BFI_Inventory_With_Reversed_Scores_6_to_8.sav
# License: CC BY 4.0 (stated on the deposit)
# Codebook: none
# 1 = disagree strongly to 5 = agree strongly. The deposit stores the 16 negatively worded items reversed and marks them with RRRRR in the name; they are returned to the answer given (6 - x) and the mark is taken off the item code. The first letter of a code is the trait. One value of 15 is dropped. Gender is known for 95 people.
# 1 later row that repeats the whole of an earlier row is dropped.
# Item text: not shipped -- the Big Five Inventory is copyrighted by its authors; the file has short item names only.
# PII: none in the file.
# id is the row position in the source file unless stated above; resp is as recorded unless stated above.

import hashlib
import os
import sys
import urllib.request

import pandas as pd

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from irw_validate._checks import run_qc  # noqa: E402

OUT = os.path.join(ROOT, "automated_finding", "irw_output")
CACHE = os.path.join(ROOT, "automated_finding", "runs", "raw_cache", "woodall_2021_bfi44")
FILES = {
    'BFI_Inventory_With_Reversed_Scores_6_to_8.sav': ('https://zenodo.org/api/records/5745575/files/BFI%20Inventory%20With%20Reversed%20Scores_6_to_8.sav/content',
        'a0615da81b77db6a26ebcf7491f78dc7c69623a783bd1ca006360a2ce1351b5c'),
}


def raw(name):
    """Download once, check the sha256, return the local path."""
    url, sha = FILES[name]
    os.makedirs(CACHE, exist_ok=True)
    path = os.path.join(CACHE, name)
    if not os.path.exists(path):
        req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 (research data)"})
        with urllib.request.urlopen(req, timeout=300) as r:
            body = r.read()
        assert hashlib.sha256(body).hexdigest() == sha, name + " changed at the source"
        with open(path, "wb") as fh:
            fh.write(body)
    with open(path, "rb") as fh:
        assert hashlib.sha256(fh.read()).hexdigest() == sha, name + " changed at the source"
    return path


def repeated(d, cols):
    """1 for a later row that repeats an earlier row's answers to all of `cols` (3 or more distinct values)."""
    x = d[cols].apply(pd.to_numeric, errors="coerce")
    return (x.duplicated() & (x.nunique(axis=1) >= 3) & (x.notna().sum(axis=1) >= 20)).astype(int)


def write(table, wide, items, allowed, covs, undo=(), top=None):
    """Melt `items` ({source column: item code}) and write one IRW table.

    `undo` lists item codes the deposit had reverse-coded; they are returned to the answer given (top - x).
    """
    items = items if isinstance(items, dict) else {c: c for c in items}
    x = wide[list(items) + covs].rename(columns=items).copy()
    x.insert(0, "id", wide["id"])
    long = x.melt(id_vars=["id"] + covs, value_vars=list(items.values()), var_name="item", value_name="resp")
    long["resp"] = pd.to_numeric(long["resp"], errors="coerce")
    long = long.dropna(subset=["resp"])
    bad = ~long["resp"].isin(allowed)
    if bad.any():
        print(table, "dropped", int(bad.sum()), "cells outside", allowed)
    long = long[~bad]
    long["resp"] = long["resp"].astype(int)
    if undo:
        assert set(undo) <= set(long["item"])
        long["resp"] = long["resp"].where(~long["item"].isin(undo), top - long["resp"])
    long = long[["id", "item", "resp"] + covs].sort_values(["id", "item"] + (["wave"] if "wave" in covs else []))
    assert not long.duplicated(["id", "item"] + (["wave"] if "wave" in covs else [])).any()
    assert long["id"].nunique() >= 100 and long["item"].nunique() == len(items)
    fails = [c for c in run_qc(long, permitted_values=allowed) if c.status == "fail"]
    assert not fails, fails
    os.makedirs(OUT, exist_ok=True)
    long.to_csv(os.path.join(OUT, table + ".csv"), index=False)
    print(f"{table}: {long['id'].nunique()} ids, {long['item'].nunique()} items, {len(long)} rows")


def main():
    d = pd.read_spss(raw('BFI_Inventory_With_Reversed_Scores_6_to_8.sav'), convert_categoricals=False)
    for c in [c for c in d.columns if c.endswith("RRRRR")]:
        d[c] = 6 - d[c]
    d.columns = [c.replace("RRRRR", "") for c in d.columns]
    d = d[d["E_Talkative"].notna()].reset_index(drop=True)
    assert len(d) == 192
    items = sorted(set([c for c in d.columns[3:47]]))
    d = d[~(d.duplicated() & (d[items].nunique(axis=1) >= 3))].reset_index(drop=True)
    assert len(d) == 191
    d["id"] = range(1, 192)
    d["cov_cohort"] = d["Cohort_1_to_8"]
    d["cov_nationality"] = d["Nat_UK1_Int2"].map({1.0: 'UK', 2.0: 'international'})
    d["cov_gender"] = d["Gender_1M_2F"].map({1.0: 'male', 2.0: 'female'})
    covs = ['cov_cohort', 'cov_nationality', 'cov_gender']
    write("woodall_2021_bfi44", d, [c for c in d.columns[3:47]], list(range(1, 6)), covs)


if __name__ == "__main__":
    main()
