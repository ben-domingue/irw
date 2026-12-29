#!/usr/bin/env python3
# Source: https://journals.plos.org/plosone/article?id=10.1371/journal.pone.0203111
# DOI: 10.1371/journal.pone.0203111
# Paper: Li, Wang & Ho (2018), PLOS ONE 13(9), e0203111.
# Data: journal.pone.0203111.s001.xlsx
# License: CC BY 4.0 (stated on the article page; the data file is the article's own supporting information)
# Codebook: none
# Cancer patients in Taiwan, 125 people. Patient Dignity Inventory, Mandarin version (25 items,
# 1-5) and PHQ-9 (0-3).
# The Rosenberg self-esteem and Demoralization Scale columns are not built: their reversed items
# were already recoded in the file and nothing in the deposit says which ones.
# Age is a category code without labels and is not carried.
# Item text: not shipped -- the file carries item numbers only.
# PII: no names, contact details, dates or locations in the file.
# id is the row position in the source file; resp is as recorded unless stated above.

import hashlib
import os
import sys
import urllib.request

import pandas as pd

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from irw_validate._checks import run_qc  # noqa: E402

OUT = os.path.join(ROOT, "automated_finding", "irw_output")
CACHE = os.path.join(ROOT, "automated_finding", "runs", "raw_cache", "li_2018_patient_dignity")
FILES = {
    "journal.pone.0203111.s001.xlsx": ("https://journals.plos.org/plosone/article/file?type=supplementary&id=10.1371/journal.pone.0203111.s001",
        "30e7e95d31226a7775df3d4bfdb32938e7e4b4c43fb3873c21e0e8b55e7f62b8"),
}


def raw(name):
    """Download once, check the sha256, return the local path."""
    url, sha = FILES[name]
    os.makedirs(CACHE, exist_ok=True)
    path = os.path.join(CACHE, name)
    if not os.path.exists(path):
        req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 (research data)"})
        with urllib.request.urlopen(req, timeout=300) as r, open(path, "wb") as fh:
            fh.write(r.read())
    with open(path, "rb") as fh:
        assert hashlib.sha256(fh.read()).hexdigest() == sha, name + " changed at the source"
    return path


def write(table, wide, items, allowed, covs):
    """Melt `items` ({source column: item code}) and write one IRW table."""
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
    long = long[["id", "item", "resp"] + covs].sort_values(["id", "item"])
    assert not long.duplicated(["id", "item"] + (["wave"] if "wave" in covs else [])).any()
    assert long["id"].nunique() >= 100 and long["item"].nunique() == len(items)
    fails = [c for c in run_qc(long, permitted_values=allowed) if c.status == "fail"]
    assert not fails, fails
    os.makedirs(OUT, exist_ok=True)
    long.to_csv(os.path.join(OUT, table + ".csv"), index=False)
    print(f"{table}: {long['id'].nunique()} ids, {long['item'].nunique()} items, {len(long)} rows")


def main():
    d = pd.read_excel(raw("journal.pone.0203111.s001.xlsx"))
    assert d.shape == (125, 86), d.shape
    d["id"] = range(1, len(d) + 1)
    d["cov_gender"] = d["sex"].map({1: "male", 2: "female"})         # 66 and 59, the article's counts
    covs = ["cov_gender"]
    write("li_2018_patient_dignity", d, {f"P{i:02d}": f"P{i:02d}" for i in range(1, 26)}, [1, 2, 3, 4, 5], covs)
    write("li_2018_phq9", d, {f"H{i:02d}": f"H{i:02d}" for i in range(1, 10)}, [0, 1, 2, 3], covs)


if __name__ == "__main__":
    main()
