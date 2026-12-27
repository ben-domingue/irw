#!/usr/bin/env python3
# Source: https://doi.org/10.34820/FK2/T6PFGZ
# DOI: 10.34820/FK2/T6PFGZ
# Hatammimi, J. (2023). Examining the Product Innovation During Covid-19 Pandemic on Purchase Decision: A Study on Culinary Business in Indonesia [Data set]. Telkom University Dataverse. https://doi.org/10.34820/FK2/T6PFGZ
# Data: Olah_Data_FIX.xlsx
# License: CC0 1.0 (stated on the deposit)
# Codebook: none
# Customers of a brownie shop in Indonesia during the COVID-19 pandemic, 342 people. resp is 1-5 as in the file; no anchor wording is given.
# Item codes are the codes that open the headings (IP1-IP12, KP1-KP16).
# Items are the statement columns of the workbook; codes are a block prefix and the position inside the block, and the first and last heading of every block are checked.
# Item text: shipped (the column headings are the statements).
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
CACHE = os.path.join(ROOT, "automated_finding", "runs", "raw_cache", "hatammimi_2023_brownie")
FILES = {
    'Olah_Data_FIX.xlsx': ('https://dataverse.telkomuniversity.ac.id/api/access/datafile/10342?format=original',
        'f063bc9dc2f651cfb74d0e035d3840ab2c0f0934c1bd98276cb764d88d4e4c0f'),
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
    d = pd.read_excel(raw('Olah_Data_FIX.xlsx'), sheet_name=0)
    assert len(d) == 342
    d["id"] = range(1, 342 + 1)
    head = [" ".join(str(c).split()) for c in d.columns]
    cols = list(d.columns)
    covs = []
    # (table, first column, last column, item prefix, start of the first heading, start of the last heading)
    for table, a, b, p, first, last in [
        ('hatammimi_2023_product_innovation', 0, 11, 'IP',
         'IP1: Menu pada Miemie Brownie merupakan ',
         'IP12: Miemie Brownie tetap memberikan pr'),
        ('hatammimi_2023_purchase_decision', 12, 27, 'KP',
         'KP1: Saya membeli produk Miemie Brownie ',
         'KP16: Saya membeli produk Miemie Brownie'),
    ]:
        assert head[a].startswith(first) and head[b].startswith(last)
        write(table, d, {cols[c]: f"{p}{c - a + 1}" for c in range(a, b + 1)}, list(range(1, 6)), covs)


if __name__ == "__main__":
    main()
