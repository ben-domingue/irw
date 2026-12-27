#!/usr/bin/env python3
# Source: https://zenodo.org/records/24120648
# DOI: 10.5281/zenodo.24120648
# Kabil, M. (2026). Survey data on artificial intelligence adoption intention among urban and regional planning students in Egypt [Data set]. Zenodo. https://doi.org/10.5281/zenodo.24120648
# Data: Data.csv
# License: CC BY 4.0 (stated on the deposit)
# Codebook: none
# 200 students, 47 items in 11 scales named in the deposit's description.
# 1 strongly disagree to 7 strongly agree, as the deposit says.
# Item text: not shipped -- the description says the English and Arabic wording is in the article's supplement; the article was not online on 2026-12-26 (searched by title).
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
CACHE = os.path.join(ROOT, "automated_finding", "runs", "raw_cache", "kabil_2026_planning_ai")
FILES = {
    'Data.csv': ('https://zenodo.org/api/records/24120648/files/Data.csv/content',
        '6ab059bbb83361b8b80b379e0f644fd7000ee741f82e1393c72ac9ce3102fd5e'),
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
    d = pd.read_csv(raw('Data.csv'))
    assert len(d) == 200
    d["id"] = range(1, 201)
    scales = {
        'pe': [f"PE{i}" for i in range(1, 5)],
        'ee': [f"EE{i}" for i in range(1, 5)],
        'si': [f"SI{i}" for i in range(1, 5)],
        'fc': [f"FC{i}" for i in range(1, 6)],
        'hm': [f"HM{i}" for i in range(1, 5)],
        'price_value': [f"PV{i}" for i in range(1, 6)],
        'relevance': [f"PR{i}" for i in range(1, 6)],
        'competence': [f"PCD{i}" for i in range(1, 5)],
        'privacy_concerns': [f"DPC{i}" for i in range(1, 5)],
        'career_pressure': [f"CMP{i}" for i in range(1, 5)],
        'intention': [f"BI{i}" for i in range(1, 5)],
    }
    every = [c for v in scales.values() for c in v]
    d["cov_repeated_row"] = repeated(d, every)
    covs = ['cov_repeated_row']
    for name, items in scales.items():
        write("kabil_2026_planning_ai_" + name, d, items, list(range(1, 8)), covs)


if __name__ == "__main__":
    main()
