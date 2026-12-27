#!/usr/bin/env python3
# Source: https://zenodo.org/records/14577475
# DOI: 10.5281/zenodo.14577475
# Hamza, M. (2024). South Asian Muslim women's access, engagement, and activity in rural green spaces and their psychological wellbeing [Data set]. Zenodo. https://doi.org/10.5281/zenodo.14577475
# Data: Data_set_RGS_PWB.sav
# License: CC BY 4.0 (stated on the deposit)
# Codebook: none
# 600 women. The depositors turned some questions around (codes that end in RC, and five of the safety questions); every table is kept as stored, so that a high number is more of the construct. The value labels of the file describe the stored numbers.
# Item text: shipped for active and affective engagement (SPSS labels). Not shipped for the safety and access questions, which are adapted from published scales, nor for the CNS (Mayer & Frantz), no grant found. The wording is in the variable labels of the file.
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
CACHE = os.path.join(ROOT, "automated_finding", "runs", "raw_cache", "hamza_2024_greenspace_engagement")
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
    d["cov_area"] = d["Q8_a"].map({1: "urban", 2: "rural"})
    scales = {
        'active': [f"Q16_{i}" for i in range(1, 8)],
        'affective': [f"Q17_{i}" for i in range(1, 7)],
        'safety': ['Concerns', 'FeelUnsafe', 'IllegalActivity', 'NightDanger', 'PPLDanger', 'Q25_6RC'],
        'access': ['Q26_1RC', 'Q26_2RC', 'Q26_3RC', 'Q26_4RC', 'Q26_5RC', 'Q26_6RC', 'Q26_7RC', 'Q26_8RC'],
        'general_access': ['Q27_1RC', 'Q27_2RC', 'Q27_3RC', 'Q27_4RC', 'Q27_5RC'],
        'connectedness': ['Q29_4', 'Q29_12', 'Q29_14', 'Q29_1RC', 'Q29_2RC', 'Q29_3RC', 'Q29_5RC', 'Q29_6RC', 'Q29_7RC', 'Q29_8RC', 'Q29_9RC', 'Q29_10RC', 'Q29_11RC', 'Q29_13RC'],
    }
    every = [c for v in scales.values() for c in v]
    covs = ['cov_age', 'cov_area']
    for name, items in scales.items():
        write("hamza_2024_greenspace_" + name, d, items, list(range(1, 6)), covs)


if __name__ == "__main__":
    main()
