#!/usr/bin/env python3
# Source: https://zenodo.org/records/17646931
# DOI: 10.5281/zenodo.17646931
# Hardiyansyah, H. (2025). Tabulasi data Ditreville [Data set]. Zenodo. https://doi.org/10.5281/zenodo.17646931
# Data: Tabulasi_data_Dit_Reville.xlsx
# License: CC BY 4.0 (stated on the deposit)
# Codebook: none
# Customers of the Indonesian clothing brand Dit Reville, 125 people. resp is 1-5 as in the file; no anchor wording is given.
# Item codes are the column names. The construct names are the deposit's own composite columns (E-WOM, Content Mkt, Green Mkt, Purchase Intention, Purchase Decision), which are left out.
# Item text: not shipped -- codes only; the deposit has no questionnaire.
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
CACHE = os.path.join(ROOT, "automated_finding", "runs", "raw_cache", "hardiyansyah_2025_ditreville")
FILES = {
    'Tabulasi_data_Dit_Reville.xlsx': ('https://zenodo.org/api/records/17646931/files/Tabulasi%20data%20Dit%20Reville.xlsx/content',
        '12823dc492acb41a72e78b5b17bdf13c600c02e757c6b43644bb394ac50f60a6'),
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
    d = pd.read_excel(raw('Tabulasi_data_Dit_Reville.xlsx'))
    assert len(d) == 125
    d["id"] = range(1, 126)
    for table, p, n in [("hardiyansyah_2025_ewom", "WOM", 5), ("hardiyansyah_2025_content_marketing", "CMT", 5), ("hardiyansyah_2025_green_marketing", "GMT", 3),
                        ("hardiyansyah_2025_purchase_intention", "PIN", 4), ("hardiyansyah_2025_purchase_decision", "PDN", 5)]:
        write(table, d, [f"{p}{i}" for i in range(1, n + 1)], [1, 2, 3, 4, 5], [])


if __name__ == "__main__":
    main()
