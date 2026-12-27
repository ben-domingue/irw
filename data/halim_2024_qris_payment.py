#!/usr/bin/env python3
# Source: https://zenodo.org/records/12734476
# DOI: 10.5281/zenodo.12734476
# Halim, E., & Putra, R. R. (2024). Investigating M-Health Acceptance by Citizens in Indonesia: Moderating Effects of E-Health Literacy [Data set]. Zenodo. https://doi.org/10.5281/zenodo.12734476
# Data: data.xlsx
# License: CC BY 4.0 (stated on the deposit)
# Codebook: the headings give the wording and the item code
# 220 users of QRIS and other contactless payment in Indonesia. The title of the deposit names m-health, but every statement in the file is about payment. The item code is the one in brackets in the heading. Statements US1 to US5 and HB1 have a code only.
# Item text: not shipped -- the statements follow published batteries (habit, continuance, expectation confirmation, protection motivation); the wording is in the headings, Indonesian and English
# PII: none in the file.
# id is the row position in the source file unless stated above; resp is as recorded unless stated above.

import hashlib
import os
import re
import sys
import urllib.request

import pandas as pd

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from irw_validate._checks import run_qc  # noqa: E402

OUT = os.path.join(ROOT, "automated_finding", "irw_output")
CACHE = os.path.join(ROOT, "automated_finding", "runs", "raw_cache", "halim_2024_qris_payment")
FILES = {
    'data.xlsx': ('https://zenodo.org/api/records/12734476/files/233_Investigating%20M-Health%20Acceptance.xlsx/content',
        '7e3ec5b5f4580a9e86ce3f3150682c56fb879f3c3b528f9cf43e4b3dad3b4a11'),
}


def raw(name):
    """Download once, check the sha256, return the local path."""
    url, sha = FILES[name]
    os.makedirs(CACHE, exist_ok=True)
    path = os.path.join(CACHE, name)
    if not os.path.exists(path):
        req = urllib.request.Request(url, headers={"User-Agent": "irw-pipeline/1.0"})
        with urllib.request.urlopen(req, timeout=1200) as r:
            body = r.read()
        assert hashlib.sha256(body).hexdigest() == sha, name + " changed at the source"
        with open(path, "wb") as fh:
            fh.write(body)
    with open(path, "rb") as fh:
        assert hashlib.sha256(fh.read()).hexdigest() == sha, name + " changed at the source"
    return path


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
    d = pd.read_excel(raw("data.xlsx"))
    assert d.shape == (220, 45)
    d.columns = [re.search(r"\(([A-Z]+\d)\)\s*$", str(c))[1] for c in d.columns]
    assert d.columns.is_unique
    d["id"] = range(1, 221)
    for name, code in (("us", "US"), ("habit", "HB"), ("continued_use", "CU"), ("word_of_mouth", "WOM"), ("sustained_use", "ST"), ("severity", "PS"), ("vulnerability", "PV"), ("confirmation", "EC"), ("response_efficacy", "RE")):
        write("halim_2024_qris_" + name, d, [f"{code}{i}" for i in range(1, 6)], [1, 2, 3, 4, 5], [])


if __name__ == "__main__":
    main()
