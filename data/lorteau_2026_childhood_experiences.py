#!/usr/bin/env python3
# Source: https://zenodo.org/records/25165209
# DOI: 10.5281/zenodo.25165209
# Paper: Lorteau (2026), ACEs, BCEs, and Psychological Distress Network, Zenodo dataset.
# Data: CNFS.csv
# License: CC BY 4.0
# Codebook: none
# 2,711 Canadian students and community adults. Adverse childhood experiences (10 items, 0/1),
# benevolent childhood experiences (10 items, 0/1), PHQ-9 and GAD-7 (0-3).
# cov_language is the source grouping: Anglo, Franco or Allo (another first language). Income,
# ethnicity and birthplace are not carried.
# Item text: not shipped -- the deposit has item numbers only.
# PII: no names, contact details, dates or locations in the file.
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
CACHE = os.path.join(ROOT, "automated_finding", "runs", "raw_cache", "lorteau_2026_childhood_experiences")
FILES = {
    "CNFS.csv": ("https://zenodo.org/api/records/25165209/files/CNFS_Network%20Study.csv/content",
        "aa96c76b8f65df5d1179f9d95e8eeea40364a8023f1df6dbb4e57a405ef9b87f"),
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
    assert not long.duplicated(["id", "item"] + (["wave"] if "wave" in covs else [])).any()
    assert long["id"].nunique() >= 100 and long["item"].nunique() == len(items)
    fails = [c for c in run_qc(long, permitted_values=allowed) if c.status == "fail"]
    assert not fails, fails
    os.makedirs(OUT, exist_ok=True)
    long.to_csv(os.path.join(OUT, table + ".csv"), index=False)
    print(f"{table}: {long['id'].nunique()} ids, {long['item'].nunique()} items, {len(long)} rows")


def main():
    d = pd.read_csv(raw("CNFS.csv"))
    assert d.shape == (2711, 44), d.shape
    d["id"] = range(1, len(d) + 1)
    d["cov_age"] = d["Age"].astype("Int64")
    d["cov_gender"] = d["Gender"].where(d["Gender"] != "No answer").str.lower()
    d["cov_sample"] = d["Sample"]
    d["cov_language"] = d["Language"]
    d["cov_education"] = d["Education"]
    covs = ["cov_age", "cov_gender", "cov_sample", "cov_language", "cov_education"]
    for table, p, n, top in [("ace", "ACE", 10, 1), ("bce", "BCE", 10, 1), ("phq9", "PHQ_", 9, 3), ("gad7", "GAD_", 7, 3)]:
        write("lorteau_2026_" + table, d, {f"{p}{i}": f"{p}{i}" for i in range(1, n + 1)}, list(range(top + 1)), covs)


if __name__ == "__main__":
    main()
