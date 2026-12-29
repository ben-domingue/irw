#!/usr/bin/env python3
# Source: https://zenodo.org/records/14577475
# DOI: 10.5281/zenodo.14577475
# Hamza, M. (2024). South Asian Muslim women's access, engagement, and activity in rural green spaces and their psychological wellbeing [Data set]. Zenodo. https://doi.org/10.5281/zenodo.14577475
# Data: Data_set_RGS_PWB.sav
# License: CC BY 4.0 (stated on the deposit)
# Codebook: none
# 600 women. The profiler's 0 to 10 answers are stored as 1 to 11. Items that end in RC were turned around by the depositors and are kept as stored.
# Item text: not shipped -- the PERMA-Profiler (Butler & Kern) is a published instrument and no grant for reposting was found; the wording is in the variable labels.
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
CACHE = os.path.join(ROOT, "automated_finding", "runs", "raw_cache", "hamza_2024_greenspace_perma")
FILES = {
    'Data_set_RGS_PWB.sav': ('https://zenodo.org/api/records/14577475/files/Data%20set%20RGS%20PWB.sav/content',
        '4b3f8739dbc61a25b268da82454d5d1ba0b74c69aa3e27a53d493e86b9501c89'),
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
    d = pd.read_spss(raw('Data_set_RGS_PWB.sav'), convert_categoricals=False)
    assert len(d) == 600
    d["id"] = range(1, 601)
    d["cov_age"] = pd.to_numeric(d["Q7_a"], errors="coerce")
    scales = {
        'perma': ['Q32_1', 'Q32_2', 'Q32_3', 'Q32_4RC', 'Q32_5', 'Q33_1', 'Q33_2', 'Q33_3', 'Q33_4', 'Q33_5RC', 'Q34_1', 'Q35_1', 'Q35_2RC', 'Q35_3', 'Q35_4RC', 'Q35_5', 'Q36_1', 'Q37_1', 'Q37_2', 'Q37_3', 'Q37_4', 'Q38_1'],
    }
    every = [c for v in scales.values() for c in v]
    covs = ['cov_age']
    for name, items in scales.items():
        write("hamza_2024_greenspace_" + name, d, items, list(range(1, 12)), covs)


if __name__ == "__main__":
    main()
