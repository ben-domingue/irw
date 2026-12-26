#!/usr/bin/env python3
# Source: https://zenodo.org/records/23313912
# DOI: 10.5281/zenodo.23313912
# Anita, T. L. (2026). From Green Participation to Repatronage: How Green Psychological Ownership and Sustainable Tourist Engagement Play a Role [Data set]. Zenodo. https://doi.org/10.5281/zenodo.23313912
# Data: Dataset_300_Green.xlsx
# License: CC BY 4.0 (stated on the deposit)
# Codebook: none
# 300 tourists. All items 1-5, no demographics: green psychological ownership (GPO, 3), participation in green activities (CGA, 3),
# sustainable tourist engagement (SI, IE, RL, II, NS, 16), green word of mouth (GWM, 4), repatronage intention (RPI, 4). Names follow the record's abstract.
# Item text: not shipped -- item codes only.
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
CACHE = os.path.join(ROOT, "automated_finding", "runs", "raw_cache", "anita_2026_green_tourism")
FILES = {
    'Dataset_300_Green.xlsx': ('https://zenodo.org/api/records/23313912/files/Dataset%20300%20Green.xlsx/content',
        '5e564b1455f5f34dc94a64fae2230cdaf26df6e4d2b1de39c39de8fa8aa461f3'),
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
    d = pd.read_excel(raw("Dataset_300_Green.xlsx"))
    assert d.shape == (300, 30)
    d["id"] = range(1, 301)
    for name, stems, n in [("green_ownership", ("GPO",), 3), ("green_participation", ("CGA",), 3), ("tourist_engagement", ("SI", "IE", "RL", "II", "NS"), 16),
                           ("green_word_of_mouth", ("GWM",), 4), ("repatronage", ("RPI",), 4)]:
        cols = [c for c in d.columns if c.startswith(stems)]
        assert len(cols) == n, name
        write(f"anita_2026_{name}", d, cols, [1, 2, 3, 4, 5], [])


if __name__ == "__main__":
    main()
