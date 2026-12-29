#!/usr/bin/env python3
# Source: https://doi.org/10.1371/journal.pmen.0000697.s001
# DOI: 10.1371/journal.pmen.0000697.s001
# Nkanjo, B. M. F., Tambe, A. B., Ufuan, A. A., Movuh, S. D., & Nicholas, T. (2026). Quality of life and its associated factors among adult PLWHA on ART in Fako Division, South West Region of Cameroon. PLOS ONE, 3(10), e0000697. https://doi.org/10.1371/journal.pmen.0000697
# Data: pmen.0000697.s001.xlsx
# License: CC BY 4.0 (stated on the deposit)
# Codebook: none
# Answers are text and are coded 1 to 5 in the order of the WHOQOL-BREF response cards, the lowest amount or satisfaction first; items 3, 4 and 26 are negative and not turned. An answer of 99 is missing. The item code is q and the number of the question. Location and the clinical columns are not used.
# Item text: not shipped -- the World Health Organization reserves rights in the WHOQOL-BREF; the column headings have the wording.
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
CACHE = os.path.join(ROOT, "automated_finding", "runs", "raw_cache", "nkanjo_2026_whoqol")
FILES = {
    'pmen.0000697.s001.xlsx': ('https://ndownloader.figshare.com/files/70685884',
        '221421ceafe495e6d709dbfffc5021b473c387d0ce5255cad1e0cf27183da2d2'),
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
    d = pd.read_excel(raw('pmen.0000697.s001.xlsx'), sheet_name="Quality of life data")
    codes = {'very poor': 1, 'poor': 2, 'neither poor nor good': 3, 'good': 4, 'very good': 5, 'very dissatisfied': 1, 'dissatisfied': 2, 'neither satisfied nor dissatisfied': 3, 'satisfied': 4, 'very satisfied': 5, 'not at all': 1, 'a little': 2, 'a moderate amount': 3, 'moderately': 3, 'very much': 4, 'mostly': 4, 'an extreme amount': 5, 'extremely': 5, 'completely': 5, 'never': 1, 'seldom': 2, 'quite often': 3, 'very often': 4, 'always': 5}
    d = d.rename(columns={c: "q" + str(c).split(")")[0] for c in d.columns[33:59]})
    for i in range(1, 27):
        d[f"q{i}"] = d[f"q{i}"].astype(str).str.split().str.join(" ").str.lower().map(codes)
    assert len(d) == 464
    d["id"] = range(1, 465)
    d["cov_age_band"] = d["Age group"]
    d["cov_gender"] = d["2. Gender"].str.lower()
    d["cov_marital_status"] = d["3. Marital status"]
    d["cov_education"] = d["5. What is your level of education"]
    covs = ['cov_age_band', 'cov_gender', 'cov_marital_status', 'cov_education']
    write("nkanjo_2026_whoqol", d, [f"q{i}" for i in range(1, 27)], list(range(1, 6)), covs)


if __name__ == "__main__":
    main()
