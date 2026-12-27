#!/usr/bin/env python3
# Source: https://zenodo.org/records/14513966
# DOI: 10.5281/zenodo.14513966
# Blanc Molina, A. (2024). Data set: Use of Rasch person-item maps to validate a theoretical model for measuring attitudes toward sexual behaviors [Data set]. Zenodo. https://doi.org/10.5281/zenodo.14513966
# Data: Sample_1.sav, Sample_2.sav
# License: CC BY 4.0 (stated on the deposit)
# Codebook: variable labels of the files
# Two samples of adults in Spain with different answer scales: 1 to 5 in sample 1 (289) and 1 to 3 in sample 2 (526), so there are two tables.
# Item text: shipped (variable and value labels, the authors' own scale; English by IRW)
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
CACHE = os.path.join(ROOT, "automated_finding", "runs", "raw_cache", "blanc_2024_tasb")
FILES = {
    'Sample_1.sav': ('https://zenodo.org/api/records/14513966/files/Sample%201.sav/content',
        'cb378c406791263e233d269885a9e424ed829b39071ad0912ae93596309be6d8'),
    'Sample_2.sav': ('https://zenodo.org/api/records/14513966/files/Sample%202.sav/content',
        'fc7a0ab59fb110a4a6e4f45cca7b29a7b042904a1d606f3c65bb613581e33387'),
}


def raw(name):
    """Download once, check the sha256, return the local path."""
    url, sha = FILES[name]
    os.makedirs(CACHE, exist_ok=True)
    path = os.path.join(CACHE, name)
    if not os.path.exists(path):
        req = urllib.request.Request(url, headers={"User-Agent": "irw-pipeline/1.0"})
        with urllib.request.urlopen(req, timeout=1200) as r:
            body = r.read()
        assert hashlib.sha256(body).hexdigest() == sha, name + " changed at the source"
        with open(path, "wb") as fh:
            fh.write(body)
    with open(path, "rb") as fh:
        assert hashlib.sha256(fh.read()).hexdigest() == sha, name + " changed at the source"
    return path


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
    for n, size, top in ((1, 289, 5), (2, 526, 3)):
        d = pd.read_spss(raw(f"Sample_{n}.sav"), convert_categoricals=False)
        assert len(d) == size
        d.columns = [str(c).upper() for c in d.columns]
        d["id"] = range(1, size + 1)
        write(f"blanc_2024_tasb_sample{n}", d, [f"TASB{i}" for i in range(1, 23)], list(range(1, top + 1)), [])


if __name__ == "__main__":
    main()
