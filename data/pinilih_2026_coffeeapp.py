#!/usr/bin/env python3
# Source: https://zenodo.org/records/21889855
# DOI: 10.5281/zenodo.21889855
# Syahryan Pinilih, R., Samsul Bahri, R., & Julyanto, A. (2026). The Effect of Digital Customer Experience on Customer Loyalty in Coffee Shop Mobile Applications in Indonesia: The Mediating Roles of Customer Satisfaction and Customer Engagement [Data set]. Zenodo. https://doi.org/10.5281/zenodo.21889855
# Data: Aplikasi_Kopi_Kenangan_Survey_Raw.xlsx
# License: CC BY 4.0 (stated on the deposit)
# Codebook: none
# 309 users, the 57 indicators the authors kept. The number in each code is the question number.
# Item text: not shipped -- the deposit holds item codes only, no wording.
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
CACHE = os.path.join(ROOT, "automated_finding", "runs", "raw_cache", "pinilih_2026_coffeeapp")
FILES = {
    'Aplikasi_Kopi_Kenangan_Survey_Raw.xlsx': ('https://zenodo.org/api/records/21889855/files/Aplikasi%20Kopi%20Kenangan_Survey_Raw.xlsx/content',
        'e3a8855d85e11767313ed502fb26136293e491c0edabb7c3bdbf773ab86ff11a'),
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
    d = pd.read_excel(raw('Aplikasi_Kopi_Kenangan_Survey_Raw.xlsx'))
    assert len(d) == 309
    d["id"] = range(1, 310)
    scales = {
        'experience': ['DCX 2', 'DCX 3', 'DCX 5', 'DCX 7', 'DCX 8', 'DCX 10', 'DCX 12', 'DCX 13', 'DCX 15', 'DCX 17', 'DCX 18', 'DCX 20', 'DCX 22', 'DCX 23', 'DCX 25', 'DCX 27', 'DCX 28', 'DCX 30'],
        'satisfaction': ['CS 2', 'CS 3', 'CS 5', 'CS 7', 'CS 8', 'CS 10', 'CS 12', 'CS 13', 'CS 15', 'CS 17', 'CS 18', 'CS 20'],
        'engagement': ['CE 1', 'CE 3', 'CE 6', 'CE 9', 'CE 10', 'CE 12', 'CE 15', 'CE 18', 'CE 21', 'CE 24', 'CE 27', 'CE 30', 'CE 33'],
        'loyalty': ['CL 2', 'CL 4', 'CL 8', 'CL 10', 'CL 13', 'CL 15', 'CL 18', 'CL 20', 'CL 22', 'CL 23', 'CL 25', 'CL 27', 'CL 28', 'CL 30'],
    }
    every = [c for v in scales.values() for c in v]
    covs = []
    for name, items in scales.items():
        write("pinilih_2026_coffeeapp_" + name, d, items, list(range(1, 6)), covs)


if __name__ == "__main__":
    main()
