#!/usr/bin/env python3
# Source: https://zenodo.org/records/24323206
# DOI: 10.5281/zenodo.24323206
# Shakhshir, M., & Hamed, M. (2026). Employees' Perceptions of ESG Practices and Innovative Work Behavior: The Mediating Role of Organizational Commitment [Data set]. Zenodo. https://doi.org/10.5281/zenodo.24323206
# Data: Data_and_Analysis.xlsx
# License: CC BY 4.0 (stated on the deposit)
# Codebook: none
# 390 employees, sheet Raw. The sheet Key names the constructs. The marker items (MV) and the single overall rating are not used.
# Item text: not shipped -- the deposit holds item codes only, no wording.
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
CACHE = os.path.join(ROOT, "automated_finding", "runs", "raw_cache", "shakhshir_2026_esg")
FILES = {
    'Data_and_Analysis.xlsx': ('https://zenodo.org/api/records/24323206/files/Data%20and%20Analysis.xlsx/content',
        'fb71f71e1d4d4d85bcf425c5e51a67eea124a0542b40432378eacda708cac879'),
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
    d = pd.read_excel(raw('Data_and_Analysis.xlsx'), sheet_name='Raw')
    assert len(d) == 390
    d["id"] = range(1, 391)
    d["cov_gender"] = d["Gender"].str.lower()
    d["cov_age"] = d["Age"].str.replace("\u2013", "-")
    d["cov_education"] = d["Educational Level"].str.replace("\u2019", "'")
    scales = {
        'esg': ['ENV1', 'ENV2', 'ENV3', 'ENV4', 'ENV5', 'SOC1', 'SOC2', 'SOC3', 'SOC4', 'SOC5', 'GOV1', 'GOV2', 'GOV3', 'GOV4', 'GOV5'],
        'commitment': [f"OC{i}" for i in range(1, 5)],
        'innovative_work': ['IG1', 'IG2', 'IG3', 'IP1', 'IP2', 'IP3', 'IR1', 'IR2', 'IR3'],
    }
    every = [c for v in scales.values() for c in v]
    covs = ['cov_gender', 'cov_age', 'cov_education']
    for name, items in scales.items():
        write("shakhshir_2026_" + name, d, items, list(range(1, 6)), covs)


if __name__ == "__main__":
    main()
