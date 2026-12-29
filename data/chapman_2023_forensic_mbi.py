#!/usr/bin/env python3
# Source: https://doi.org/10.6084/m9.figshare.24082113
# DOI: 10.6084/m9.figshare.24082113
# Chapman, K. (2023). Psychological Flexibility, Coping, and Attachment Style in Predicting Secondary Traumatic Stress and Burnout In Forensic Inpatient Staff [Data set]. figshare. https://doi.org/10.6084/m9.figshare.24082113
# Data: Data_original_final.sav
# License: CC BY 4.0 (stated in the deposit's DataCite record)
# Codebook: none
# 102 staff of forensic inpatient services in health care. The free-text ethnicity and the staff code are not used. Cells with -1 are missing.
# Item text: not shipped -- codes only; published instruments.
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
CACHE = os.path.join(ROOT, "automated_finding", "runs", "raw_cache", "chapman_2023_forensic_mbi")
FILES = {
    'Data_original_final.sav': ('https://ndownloader.figshare.com/files/42255480',
        '5a0823046a139742c47f41c120eed2164034abc324d2deaaf799eacb0fac2c9f'),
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
    d = pd.read_spss(raw('Data_original_final.sav'), convert_categoricals=False)
    assert len(d) == 102
    d["id"] = range(1, 103)
    d["cov_sex"] = d["Sex"].map({1: "male", 2: "female"})
    scales = {
        'mbi': [f"MBI_{i}" for i in range(1, 23)],
    }
    every = [c for v in scales.values() for c in v]
    covs = ['cov_sex']
    for name, items in scales.items():
        write("chapman_2023_forensic_" + name, d, items, list(range(0, 7)), covs)


if __name__ == "__main__":
    main()
