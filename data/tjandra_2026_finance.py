#!/usr/bin/env python3
# Source: https://zenodo.org/records/24827470
# DOI: 10.5281/zenodo.24827470
# Tjandra, M. K., & Capnary, M. C. (2026). Strengthening Employee Well-Being in the Financial Sector: A Job Demands-Resources Perspective on Burnout among Low-Level Employees (DATA) [Data set]. Zenodo. https://doi.org/10.5281/zenodo.24827470
# Data: Tabulasi_Data.xlsx
# License: CC BY 4.0 (stated on the deposit)
# Codebook: none
# The 142 employees of the sheet Tabulasi, who passed the screening questions. The time stamps, region and employer are not used.
# Item text: not shipped -- the response sheet has the Indonesian wording as headings; the items are adaptations of published scales (support, autonomy, burnout) and no grant was found.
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
CACHE = os.path.join(ROOT, "automated_finding", "runs", "raw_cache", "tjandra_2026_finance")
FILES = {
    'Tabulasi_Data.xlsx': ('https://zenodo.org/api/records/24827470/files/Tabulasi%20Data.xlsx/content',
        'be6995d2ee4cde1875f10185528fce32e11bcf4f8b6547fd8ca096f313ffd255'),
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
    d = pd.read_excel(raw('Tabulasi_Data.xlsx'), sheet_name='Tabulasi')
    assert len(d) == 142
    d["id"] = range(1, 143)
    scales = {
        'org_support': [f"POS{i}" for i in range(1, 7)],
        'autonomy': [f"JA{i}" for i in range(1, 7)],
        'satisfaction': [f"JS{i}" for i in range(1, 7)],
        'burnout': [f"EB{i}" for i in range(1, 7)],
    }
    every = [c for v in scales.values() for c in v]
    covs = []
    for name, items in scales.items():
        write("tjandra_2026_finance_" + name, d, items, list(range(1, 6)), covs)


if __name__ == "__main__":
    main()
