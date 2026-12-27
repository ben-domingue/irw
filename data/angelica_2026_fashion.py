#!/usr/bin/env python3
# Source: https://zenodo.org/records/23695486
# DOI: 10.5281/zenodo.23695486
# Angelica, V. A., Pranata, R. P. P., Setiawan, F. K., & Lukito, D. (2026). Determinants of Gen Z's Repurchase Intention in Online Fashion [Data set]. Zenodo. https://doi.org/10.5281/zenodo.23695486
# Data: 20261027_Determinants_of_Gen_Z_s_Repurchase_Intention_in_Online_Fashion_to_Zenodo.xlsx
# License: CC BY 4.0 (stated on the deposit)
# Codebook: none
# 311 people of the sheet Clean Data, 25 items in five blocks of five; the row above the headings names the construct of each block. Each column heading is the question with its code at the end; the code is the item. PQ4 ("deteriorate quickly") is worded the other way round and is stored as answered.
# City, the highest price paid, occupation and the time of the answer are not used.
# Item text: shipped (column headings, English as deposited; the deposit does not say in which language people were asked).
# PII: none in the file.
# id is the row position in the source file unless stated above; resp is as recorded unless stated above.

import hashlib
import os
import sys
import urllib.request

import pandas as pd
import re

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from irw_validate._checks import run_qc  # noqa: E402

OUT = os.path.join(ROOT, "automated_finding", "irw_output")
CACHE = os.path.join(ROOT, "automated_finding", "runs", "raw_cache", "angelica_2026_fashion")
FILES = {
    '20261027_Determinants_of_Gen_Z_s_Repurchase_Intention_in_Online_Fashion_to_Zenodo.xlsx': ("https://zenodo.org/api/records/23695486/files/20261027%20Determinants%20of%20Gen%20Z's%20Repurchase%20Intention%20in%20Online%20Fashion%20to%20Zenodo.xlsx/content",
        '7769917400901761e8d54c4c8b7bccb7b35c42e877e2c4f5b6084d34dd75c539'),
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
    d = pd.read_excel(raw('20261027_Determinants_of_Gen_Z_s_Repurchase_Intention_in_Online_Fashion_to_Zenodo.xlsx'), sheet_name='Clean Data', header=1)
    d = d.rename(columns={c: re.search(r"\(([A-Z]{2}\d)\)\s*$", c).group(1) for c in d.columns[9:34]})
    assert len(d) == 311
    d["id"] = range(1, 312)
    d["cov_age"] = d["Age"].astype(str).str.replace("\u2013", "-")
    d["cov_gender"] = d["Gender"].str.lower()
    scales = {
        'repurchase': [f"RI{i}" for i in range(1, 6)],
        'perceived_quality': [f"PQ{i}" for i in range(1, 6)],
        'price_perception': [f"PP{i}" for i in range(1, 6)],
        'reliability': [f"RE{i}" for i in range(1, 6)],
        'satisfaction': [f"CS{i}" for i in range(1, 6)],
    }
    every = [c for v in scales.values() for c in v]
    d["cov_repeated_row"] = repeated(d, every)
    covs = ['cov_age', 'cov_gender', 'cov_repeated_row']
    for name, items in scales.items():
        write("angelica_2026_fashion_" + name, d, items, list(range(1, 8)), covs)


if __name__ == "__main__":
    main()
