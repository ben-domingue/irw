#!/usr/bin/env python3
# Source: https://zenodo.org/records/22011978
# DOI: 10.5281/zenodo.22011978
# Hartmann, P. (2026). Survey data on conspicuous consumption motives, perceived consumer effectiveness, environmental concern and sustainable clothing purchase behaviour [Data set]. Zenodo. https://doi.org/10.5281/zenodo.22011978
# Data: 23_sustainable_clothing.sav
# License: CC BY 4.0 (stated on the deposit)
# Codebook: none
# 600 people. Green trust (GT) and purchase behaviour (PB) have two items each and are left out.
# The deposit does not say which end of the scale is agreement.
# Item text: not shipped -- the variable labels carry the English wording; the status and greenwashing items look adapted from published scales (Marcoux et al. 1997; Chen & Chang 2013), the others were not traced, and no grant was found.
# PII: the survey company's respondent code is replaced by the row position.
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
CACHE = os.path.join(ROOT, "automated_finding", "runs", "raw_cache", "hartmann_2026_clothing")
FILES = {
    '23_sustainable_clothing.sav': ('https://zenodo.org/api/records/22011978/files/23%20sustainable%20clothing.sav/content',
        'fd7a0978ff256feb4a088ac81a97604b9af7a5d61378d06efa8611edb2f06564'),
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
    d = pd.read_spss(raw('23_sustainable_clothing.sav'), convert_categoricals=False)
    assert len(d) == 600
    d["id"] = range(1, 601)
    d["cov_age"] = d["AGE"]
    d["cov_gender"] = d["GENDER"].map({1: "female", 2: "male", 3: "non-binary"})
    scales = {
        'conspicuous': [f"CC{i}" for i in range(1, 8)],
        'env_concern': [f"EC{i}" for i in range(1, 5)],
        'pce': [f"PCE{i}" for i in range(1, 5)],
        'greenwashing': [f"PG{i}" for i in range(1, 6)],
    }
    every = [c for v in scales.values() for c in v]
    d["cov_repeated_row"] = repeated(d, every)
    covs = ['cov_age', 'cov_gender', 'cov_repeated_row']
    for name, items in scales.items():
        write("hartmann_2026_clothing_" + name, d, items, list(range(1, 8)), covs)


if __name__ == "__main__":
    main()
