#!/usr/bin/env python3
# Source: https://zenodo.org/records/1183367
# DOI: 10.5281/zenodo.1183367
# Welcome, S. E., & Meza, R. A. (2018). Dimensions of the Adult Reading History Questionnaire and their relationships with reading ability. Reading and Writing, 32(5), 1295-1317. https://doi.org/10.1007/s11145-018-9912-z
# Data: arhq_dataset_april2017_demo_1_.xls
# License: CC BY-NC 4.0 (stated on the deposit)
# Codebook: none
# 460 university students from nine studies of one laboratory. Adult Reading History Questionnaire, 23 items, 0 to 4.
# People could mark a point between two numbers, so halves are answers and are kept (resp runs in steps of 0.5).
# Five rows repeat another row's answers; they come from different people. The same participant numbers were reused across studies, so the id is the row.
# The standardized reading and vocabulary scores in the file are totals and are not used.
# Item text: not shipped -- the file has question numbers only, and the ARHQ (Lefly & Pennington) is a published instrument with no grant found.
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
CACHE = os.path.join(ROOT, "automated_finding", "runs", "raw_cache", "welcome_2018_arhq")
FILES = {
    'arhq_dataset_april2017_demo_1_.xls': ('https://zenodo.org/api/records/1183367/files/arhq_dataset_april2017_demo(1).xls/content',
        'e1313bfb14606c4cc7c3d5e4366fbeae1a3d23f3f6e0fb25710eb4ec67bb91ba'),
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
    d = pd.read_excel(raw("arhq_dataset_april2017_demo_1_.xls"))
    assert len(d) == 460
    d["id"] = range(1, 461)
    d["cov_study"] = d["experiment"].str.strip().str.lower()
    d["cov_sex"] = d["sex"].map({"F": "female", "M": "male"})
    d["cov_age"] = pd.to_numeric(d["age"], errors="coerce")
    covs = ["cov_study", "cov_sex", "cov_age"]
    long = d.melt(id_vars=["id"] + covs, value_vars=[f"q{i}" for i in range(1, 24)], var_name="item", value_name="resp")
    long["resp"] = pd.to_numeric(long["resp"], errors="coerce")
    long = long.dropna(subset=["resp"])
    steps = [i / 2 for i in range(0, 10)]
    bad = ~long["resp"].isin(steps)
    print("dropped", int(bad.sum()), "cells that are not on a half step:", sorted(long.loc[bad, "resp"].unique()))
    long = long.loc[~bad, ["id", "item", "resp"] + covs].sort_values(["id", "item"])
    assert not long.duplicated(["id", "item"]).any()
    fails = [c for c in run_qc(long, permitted_values=steps) if c.status == "fail"]
    assert not fails, fails
    os.makedirs(OUT, exist_ok=True)
    long.to_csv(os.path.join(OUT, "welcome_2018_arhq.csv"), index=False)
    print("welcome_2018_arhq", long["id"].nunique(), "ids", long["item"].nunique(), "items", len(long), "rows")


if __name__ == "__main__":
    main()
