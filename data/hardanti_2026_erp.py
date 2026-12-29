#!/usr/bin/env python3
# Source: https://doi.org/10.6084/m9.figshare.31951647
# DOI: 10.6084/m9.figshare.31951647
# Hardanti, K. N., & T, S. (2026). Raw Survey Data on ERP Success and Organizational Performance in Indonesian State-Owned Banks [Data set]. figshare. https://doi.org/10.6084/m9.figshare.31951647
# Data: Dataset.xlsx
# License: CC BY 4.0 (stated on the deposit)
# Codebook: none
# 281 people. The description names the constructs. CO is used for two of them in the deposit, ICTS and ICTI are not named, and GOR, TRI and BHV have two items; all are left out.
# The deposit does not say which end of the scale is agreement.
# Item text: not shipped -- the data dictionary the description mentions is not in the deposit.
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
CACHE = os.path.join(ROOT, "automated_finding", "runs", "raw_cache", "hardanti_2026_erp")
FILES = {
    'Dataset.xlsx': ('https://ndownloader.figshare.com/files/63523011',
        'e3f96be6e4ba0e9b2e7191fac9e0252428b2b31012087e02d005655c6a079d60'),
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
    d = pd.read_excel(raw('Dataset.xlsx'))
    assert len(d) == 281
    d["id"] = range(1, 282)
    scales = {
        'information_quality': [f"IQ{i}" for i in range(1, 6)],
        'system_quality': [f"SYQ{i}" for i in range(1, 5)],
        'service_quality': [f"SEQ{i}" for i in range(1, 4)],
        'organizational_climate': [f"OC{i}" for i in range(1, 11)],
        'satisfaction': [f"SAT{i}" for i in range(1, 4)],
        'performance': [f"PER{i}" for i in range(1, 4)],
    }
    every = [c for v in scales.values() for c in v]
    d["cov_repeated_row"] = repeated(d, every)
    covs = ['cov_repeated_row']
    for name, items in scales.items():
        write("hardanti_2026_erp_" + name, d, items, list(range(1, 6)), covs)


if __name__ == "__main__":
    main()
