#!/usr/bin/env python3
# Source: https://zenodo.org/records/20573110
# DOI: 10.5281/zenodo.20573110
# Paper: Ayala-Godoy (2026), Dataset on Psychometric Evaluation of the Puerto Rican Spanish Adaptation of the Statistical Anxiety Rating Scale, Zenodo.
# Data: data.csv
# License: CC BY 4.0
# Codebook: https://zenodo.org/api/records/20573110/files/data_diccionary.csv.xlsx/content
# Statistics Anxiety Rating Scale (STARS), Puerto Rican Spanish, 51 items, 1-5, 136 people. Item
# codes follow the data dictionary (P plus the column number).
# Item text: not shipped -- the Spanish items are in the data dictionary; rights to the wording were not checked.
# PII: no names, contact details, dates or locations in the file.
# id is the row position in the source file; resp is as recorded unless stated above.

import hashlib
import os
import sys
import urllib.request

import pandas as pd

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from irw_validate._checks import run_qc  # noqa: E402

OUT = os.path.join(ROOT, "automated_finding", "irw_output")
CACHE = os.path.join(ROOT, "automated_finding", "runs", "raw_cache", "ayalagodoy_2026_stars")
FILES = {
    "data.csv": ("https://zenodo.org/api/records/20573110/files/data.csv/content",
        "e9a3202c02962cf883842af2a44a302ce7208d8451ff93915c6070cabd993191"),
}


def raw(name):
    """Download once, check the sha256, return the local path."""
    url, sha = FILES[name]
    os.makedirs(CACHE, exist_ok=True)
    path = os.path.join(CACHE, name)
    if not os.path.exists(path):
        req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 (research data)"})
        with urllib.request.urlopen(req, timeout=300) as r, open(path, "wb") as fh:
            fh.write(r.read())
    with open(path, "rb") as fh:
        assert hashlib.sha256(fh.read()).hexdigest() == sha, name + " changed at the source"
    return path


def write(table, wide, items, allowed, covs):
    """Melt `items` ({source column: item code}) and write one IRW table."""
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
    long = long[["id", "item", "resp"] + covs].sort_values(["id", "item"])
    assert not long.duplicated(["id", "item"] + (["wave"] if "wave" in covs else [])).any()
    assert long["id"].nunique() >= 100 and long["item"].nunique() == len(items)
    fails = [c for c in run_qc(long, permitted_values=allowed) if c.status == "fail"]
    assert not fails, fails
    os.makedirs(OUT, exist_ok=True)
    long.to_csv(os.path.join(OUT, table + ".csv"), index=False)
    print(f"{table}: {long['id'].nunique()} ids, {long['item'].nunique()} items, {len(long)} rows")


def main():
    d = pd.read_csv(raw("data.csv"))
    assert d.shape == (136, 51), d.shape
    items = {c: "P" + c for c in d.columns}                           # P1 to P51 in the deposit's data dictionary
    d["id"] = range(1, len(d) + 1)
    write("ayalagodoy_2026_stars", d, items, [1, 2, 3, 4, 5], [])


if __name__ == "__main__":
    main()
