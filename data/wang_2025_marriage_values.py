#!/usr/bin/env python3
# Source: https://doi.org/10.1371/journal.pone.0334596
# DOI: 10.1371/journal.pone.0334596
# Wang, Z., Yang, H., & Jiang, Y. (2025). Online exposure to marriage information and marriage expectations of Generation Z in China: The roles of marriage value and relative information exposure. PLOS One, 20(10), e0334596. https://doi.org/10.1371/journal.pone.0334596
# Data: journal.pone.0334596.s007.xlsx
# License: CC BY 4.0 (stated in the article)
# Codebook: https://journals.plos.org/plosone/article/file?type=supplementary&id=10.1371/journal.pone.0334596.s008
# 1,390 people aged up to 29 in 31 provinces.
# Item text: shipped (the English headings of the sheet answers, which is the same data with labels; the survey was in Chinese).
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
CACHE = os.path.join(ROOT, "automated_finding", "runs", "raw_cache", "wang_2025_marriage_values")
FILES = {
    'journal.pone.0334596.s007.xlsx': ('https://journals.plos.org/plosone/article/file?type=supplementary&id=10.1371/journal.pone.0334596.s007',
        'f3d9c74a8ef42d3b582e9c2a76e44dc334eb1a09139e4a89aee9a147aa59ec84'),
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
    d = pd.read_excel(raw('journal.pone.0334596.s007.xlsx'), sheet_name='data')
    assert len(d) == 1390
    d["id"] = range(1, 1391)
    scales = {
        'utility': ['MUV-Em1', 'MUV-Em2', 'MUV-Em3', 'MUV-S1', 'MUV-S2', 'MUV-S3', 'MUV-Ec1', 'MUV-Ec2', 'MUV-Ec3', 'MUV-FC1', 'MUV-FC2'],
        'cost': ['MCV-Ps1', 'MCV-Ps2', 'MCV-Ps3', 'MCV-O1', 'MCV-O2', 'MCV-O3', 'MCV-Ec1', 'MCV-Ec2', 'MCV-Ec3', 'MCV-Py1', 'MCV-Py2', 'MCV-Py3'],
    }
    every = [c for v in scales.values() for c in v]
    d["cov_repeated_row"] = repeated(d, every)
    covs = ['cov_repeated_row']
    for name, items in scales.items():
        write("wang_2025_marriage_" + name, d, items, list(range(1, 6)), covs)


if __name__ == "__main__":
    main()
