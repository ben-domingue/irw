#!/usr/bin/env python3
# Source: https://zenodo.org/records/13833970
# DOI: 10.1371/journal.pone.0305192
# Paper: Michel, Baenziger, Brodbeck, Mader, Kuehni & Roser (2024), PLOS ONE 19(7), e0305192.
# Data: BSI_GenPop_CH_data.csv
# License: CC BY 4.0 (Zenodo record)
# Codebook: https://zenodo.org/records/13833970/files/Data_Dictionnairy_BSI.xlsx
# Brief Symptom Inventory, 53 items, 0-4, 1,238 people from the Swiss general population, answered
# in German, French or Italian (cov_language). The original answers are used, not the *_imp
# columns, in which missing answers were filled in. The norm and T-score columns are not carried.
# Item text: not shipped -- the Brief Symptom Inventory is a commercial test.
# PII: none found (all columns read; no names, emails, dates of birth or free-text identifiers).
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
CACHE = os.path.join(ROOT, "automated_finding", "runs", "raw_cache", "michel_2024_bsi")
FILES = {
    "BSI_GenPop_CH_data.csv": ("https://zenodo.org/records/13833970/files/BSI_GenPop_CH_data.csv?download=1",
        "2e99a727a552f08280e1dd2cc9da0736dfb3a5bc9c1a9fd5dff0a32a90f2070e"),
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
    assert not long.duplicated(["id", "item"]).any()
    assert long["id"].nunique() >= 100 and long["item"].nunique() == len(items)
    fails = [c for c in run_qc(long, permitted_values=allowed) if c.status == "fail"]
    assert not fails, fails
    os.makedirs(OUT, exist_ok=True)
    long.to_csv(os.path.join(OUT, table + ".csv"), index=False)
    print(f"{table}: {long['id'].nunique()} ids, {long['item'].nunique()} items, {len(long)} rows")


def main():
    d = pd.read_csv(raw("BSI_GenPop_CH_data.csv"), low_memory=False)
    assert d.shape == (1238, 492), d.shape
    d["id"] = range(1, len(d) + 1)
    covs = []
    for src, cov in [("sex", "cov_gender"), ("age_rounded", "cov_age"), ("language", "cov_language"), ("nat", "cov_nationality"),
                     ("migration", "cov_migration_background"), ("educ_upper_cat4", "cov_education"), ("employ_cat3_ret", "cov_employment")]:
        d[cov] = d[src]
        covs.append(cov)
    write("michel_2024_bsi", d, {f"bsi_{i}": f"bsi_{i}" for i in range(1, 54)}, [0, 1, 2, 3, 4], covs)


if __name__ == "__main__":
    main()
