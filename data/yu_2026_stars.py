#!/usr/bin/env python3
# Source: https://zenodo.org/records/24168066
# DOI: 10.5281/zenodo.24168066
# Paper: Yu (2026), Examining the Six-Dimensional Structure of the STARS: An Item-Level Network Analysis, Zenodo.
# Data: stars_responses_182.csv
# License: CC BY 4.0
# Codebook: none
# Statistics Anxiety Rating Scale (STARS), 51 items, 1-5, 182 university students.
# Item text: not shipped -- the deposit has item numbers only.
# PII: the survey platform response id is replaced by the row index; ethnicity is not carried.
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
CACHE = os.path.join(ROOT, "automated_finding", "runs", "raw_cache", "yu_2026_stars")
FILES = {
    "stars_responses_182.csv": ("https://zenodo.org/api/records/24168066/files/stars_responses_182.csv/content",
        "b2df35b05f93a9b6eb37066bb98646c7ea484dcbb3a83eac3adf546779cbfcb1"),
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
    d = pd.read_csv(raw("stars_responses_182.csv"))
    assert d.shape == (182, 58), d.shape
    d["id"] = range(1, len(d) + 1)
    d["cov_gender"] = d["gender"].str.lower()
    d["cov_year_of_study"] = d["year_of_study"].astype("Int64")
    d["cov_semester"] = d["sem"]
    items = {f"item_{i}": f"item_{i}" for i in range(1, 52)}
    write("yu_2026_stars", d, items, [1, 2, 3, 4, 5], ["cov_gender", "cov_year_of_study", "cov_semester"])


if __name__ == "__main__":
    main()
