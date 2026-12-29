#!/usr/bin/env python3
# Source: https://zenodo.org/records/23322360
# DOI: 10.5281/zenodo.23322360
# Evans, Merdianto, S. J., Geraldo, B., & Prihandoko, D. (2026). Data Driven Analysis of Repurchase Intention in E-Commerce Platforms: The Roles of Perceived Convenience, Perceived Value, e-WOM, and Trust [Data set]. Zenodo. https://doi.org/10.5281/zenodo.23322360
# Data: DATA_Paper_Analysis_of_Repurchase_Intention_in_E-Commerce_Platforms_The_Roles_of_Perceived_Convenience_Perceived_Value_e-WOM_and_Trust.xlsx
# License: CC BY 4.0 (stated on the deposit)
# Codebook: none
# 390 people, 20 items; the title names the five constructs.
# The deposit does not say which end of the scale is agreement.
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
CACHE = os.path.join(ROOT, "automated_finding", "runs", "raw_cache", "evans_2026_ecommerce")
FILES = {
    'DATA_Paper_Analysis_of_Repurchase_Intention_in_E-Commerce_Platforms_The_Roles_of_Perceived_Convenience_Perceived_Value_e-WOM_and_Trust.xlsx': ('https://zenodo.org/api/records/23322360/files/DATA%20Paper%20Analysis%20of%20Repurchase%20Intention%20in%20E-Commerce%20Platforms%20The%20Roles%20of%20Perceived%20Convenience,%20Perceived%20Value,%20e-WOM,%20and%20Trust.xlsx/content',
        '7c03bbf8a7d5c2d7916629f9bd04b373a23cf095fb2e141e9a3afb42d82d2efc'),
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
    d = pd.read_excel(raw('DATA_Paper_Analysis_of_Repurchase_Intention_in_E-Commerce_Platforms_The_Roles_of_Perceived_Convenience_Perceived_Value_e-WOM_and_Trust.xlsx'))
    assert len(d) == 390
    d["id"] = range(1, 391)
    scales = {
        'convenience': [f"PC{i}" for i in range(1, 6)],
        'value': [f"PV{i}" for i in range(1, 4)],
        'ewom': [f"EM{i}" for i in range(1, 4)],
        'trust': [f"TS{i}" for i in range(1, 6)],
        'repurchase': [f"RI{i}" for i in range(1, 5)],
    }
    every = [c for v in scales.values() for c in v]
    d["cov_repeated_row"] = repeated(d, every)
    covs = ['cov_repeated_row']
    for name, items in scales.items():
        write("evans_2026_ecommerce_" + name, d, items, list(range(1, 6)), covs)


if __name__ == "__main__":
    main()
