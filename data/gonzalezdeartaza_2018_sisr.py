#!/usr/bin/env python3
# Source: https://figshare.com/articles/S1_Dataset/5709709
# DOI: 10.6084/m9.figshare.5709709
# Gonzalez de Artaza, M., Catalan, A., Angosto, V., Valverde, C., Bilbao, A., van Os, J., & Gonzalez-Torres, M. A. (2018). Can an experimental white noise task assess psychosis vulnerability in adult healthy controls?. PLOS ONE, 13(2), e0192373. https://doi.org/10.1371/journal.pone.0192373
# Data: S1_Dataset.Suporting_material.dta
# License: CC BY 4.0 (stated on the deposit)
# Codebook: none
# 185 people, rated by the interviewer, 1 present and 0 absent.
# Item text: not shipped -- a published interview (SIS-R) with no grant found; short English names are in the variable labels.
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
CACHE = os.path.join(ROOT, "automated_finding", "runs", "raw_cache", "gonzalezdeartaza_2018_sisr")
FILES = {
    'S1_Dataset.Suporting_material.dta': ('https://ndownloader.figshare.com/files/10015045',
        '999cf20cecd7597c95ec93e4c2171ba72932a15ef82fdcd551337bbf31918df1'),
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
    d = pd.read_stata(raw('S1_Dataset.Suporting_material.dta'), convert_categoricals=False)
    assert len(d) == 185
    d["id"] = range(1, 186)
    d["cov_sex_code"] = d["sex"]
    d["cov_age"] = d["age"]
    covs = ['cov_sex_code', 'cov_age']
    write("gonzalezdeartaza_2018_sisr", d, [f"sisr{i}" for i in range(1, 16)], list(range(0, 2)), covs)


if __name__ == "__main__":
    main()
