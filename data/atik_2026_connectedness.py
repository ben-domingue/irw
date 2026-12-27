#!/usr/bin/env python3
# Source: https://zenodo.org/records/20113187
# DOI: 10.5281/zenodo.20113187
# Atik, S. (2026). Social Connectedness and Perceptions of Loneliness [Data set]. Zenodo. https://doi.org/10.5281/zenodo.20113187
# Data: AFA.sav, dfa..sav
# License: CC BY 4.0 (stated on the deposit)
# Codebook: none
# 568 answers of the sample for the exploratory analysis (rows without answers are left out) and 290 of the confirmatory sample.
# Item text: not shipped -- no variable labels for the items; the scale is not named.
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
CACHE = os.path.join(ROOT, "automated_finding", "runs", "raw_cache", "atik_2026_connectedness")
FILES = {
    'AFA.sav': ('https://zenodo.org/api/records/20113187/files/AFA.sav/content',
        '2fa9b70eb4307e64299c7820561c1e25baa327c7e4b37a74ff522369b70905a6'),
    'dfa..sav': ('https://zenodo.org/api/records/20113187/files/dfa..sav/content',
        '9f98db0e7ee815857660a5da170b188218ff3b6847bc0a78f0694310b89b962a'),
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
    d = pd.concat([pd.read_spss(raw('AFA.sav'), convert_categoricals=False).dropna(subset=['I2']).assign(cov_study='exploratory'), pd.read_spss(raw('dfa..sav'), convert_categoricals=False).assign(cov_study='confirmatory')], ignore_index=True)
    assert len(d) == 858
    d["id"] = range(1, 859)
    scales = {
        'connectedness': [f"I{i}" for i in range(1, 13)],
    }
    every = [c for v in scales.values() for c in v]
    covs = ['cov_study']
    for name, items in scales.items():
        write("atik_2026_" + name, d, items, list(range(1, 6)), covs)


if __name__ == "__main__":
    main()
