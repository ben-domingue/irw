#!/usr/bin/env python3
# Source: https://zenodo.org/records/7736935
# DOI: 10.5281/zenodo.7736935
# Knopik, T. (2023). SDT - A climate conducive to self-determination of gifted students [Data set]. Zenodo. https://doi.org/10.5281/zenodo.7736935
# Data: Baza_liceum.sav
# License: CC BY 4.0 (stated on the deposit)
# Codebook: none
# 156 students of the secondary school file. The code is LM plus the position of the statement in the file.
# Item text: not shipped -- the variable labels hold the Polish wording; the statements match a published achievement motivation inventory (LMI), which is sold.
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
CACHE = os.path.join(ROOT, "automated_finding", "runs", "raw_cache", "knopik_2023_achievement")
FILES = {
    'Baza_liceum.sav': ('https://zenodo.org/api/records/7736935/files/Baza%20liceum.sav/content',
        '846be2be9fe6d64485de2ba402d44464942891dc262d53e0fc571a379f82abf2'),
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
    d = pd.read_spss(raw('Baza_liceum.sav'), convert_categoricals=False)
    heads = list(d.columns)
    i = [k for k, h in enumerate(heads) if h.startswith("Abyunikn")][0]
    assert heads[i + 29].startswith("Ważnejestdlamniepodnoszenie")
    d = d.rename(columns={h: f"LM{k}" for k, h in enumerate(heads[i:i + 30], 1)})
    assert len(d) == 156
    d["id"] = range(1, 157)
    d["cov_gender"] = d["Płeć"].map({"mężczyzna": "male", "kobieta": "female"})
    d["cov_age"] = d["wiek"]
    scales = {
        'achievement': [f"LM{i}" for i in range(1, 31)],
    }
    every = [c for v in scales.values() for c in v]
    covs = ['cov_gender', 'cov_age']
    for name, items in scales.items():
        write("knopik_2023_" + name, d, items, list(range(1, 8)), covs)


if __name__ == "__main__":
    main()
