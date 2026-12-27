#!/usr/bin/env python3
# Source: https://osf.io/2vg6m/
# DOI: 10.1016/j.cities.2024.105088
# Noël, T., & Dardenne, B. (2024). Psychological ownership to enhance public green space loyalty. Cities, 151, 105088. https://doi.org/10.1016/j.cities.2024.105088
# Data: 01_dataset_3.csv
# License: CC BY 4.0 (stated on the OSF node)
# Codebook: https://osf.io/download/7hxfs/
# Online experiment on a public green space, 414 people. Place attachment, psychological ownership, perceived crowdedness and perceived beauty, 3 items each, 1-7.
# Two texts were varied between people: cov_attachment_condition and cov_ownership_condition are the file's codes (-1 low, 1 high).
# Two intention items and two behaviour items are left out (fewer than three items). The 150-person pretest, deposited twice, is not built.
# Item text: not shipped -- wording is in the deposit's 00_Codebook.txt; items come from published scales with no grant found.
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
CACHE = os.path.join(ROOT, "automated_finding", "runs", "raw_cache", "noel_2024_green_space")
FILES = {
    '01_dataset_3.csv': ('https://osf.io/download/5up23/',
        '40a05c78d7b63e6c452ee9cccfd6aeeaffce4b664bb849bd242fb51238909fd7'),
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
    d = pd.read_csv(raw("01_dataset_3.csv"), sep=";", decimal=",")
    assert len(d) == 414
    d["id"] = range(1, 415)
    d["cov_age"] = d["age"]
    d["cov_attachment_condition"] = d["pa_cond"]
    d["cov_ownership_condition"] = d["po_cond"]
    covs = ["cov_age", "cov_attachment_condition", "cov_ownership_condition"]
    for code, table in (("pa", "place_attachment"), ("po", "psychological_ownership"), ("pc", "crowdedness"), ("pb", "beauty")):
        write("noel_2024_" + table, d, [f"{code}_{i}" for i in (1, 2, 3)], [1, 2, 3, 4, 5, 6, 7], covs)


if __name__ == "__main__":
    main()
