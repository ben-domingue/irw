#!/usr/bin/env python3
# Source: https://doi.org/10.6084/m9.figshare.31566529.v1
# DOI: 10.6084/m9.figshare.31566529.v1
# Miller, K. (2026). Resilience Mediates the Relationship Between Social Connectedness and Depressive Symptoms in an Australian Sample (Open-Access Data) [Data set]. figshare. https://doi.org/10.6084/m9.figshare.31566529.v1
# Data: Data_File.xlsx
# License: CC BY 4.0 (CC BY 4.0 on the DataCite record)
# Codebook: none
# Adults in Australia, 620 people. DASS-21, 0-3; Brief Resilience Scale, 6 items, 1-5; Social Connectedness Scale-Revised, 20 items, 1-6.
# Codes are the end of each column heading (DASS-21_1, BRS_1, SCS-R_1). Answers are as given; some items are worded the other way.
# Gender codes have no labels in the file and are left out.
# Item text: shipped for DASS-21 (first data row holds the statements); the other two are held -- published scales with no terms found.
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
CACHE = os.path.join(ROOT, "automated_finding", "runs", "raw_cache", "miller_2026_connectedness")
FILES = {
    'Data_File.xlsx': ('https://ndownloader.figshare.com/files/62515483',
        'ce4b91792f45dc421966b3ec76af5a0219afd06755163c640380c0ed82818774'),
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
    d = pd.read_excel(raw("Data_File.xlsx"))
    assert "wind down" in d.loc[0, "Q5 - DASS-21_1"]
    d = d.iloc[1:].reset_index(drop=True)
    assert len(d) == 620
    d["id"] = range(1, 621)
    d["cov_age"] = pd.to_numeric(d["Q1 - Age"], errors="coerce")
    for name, p, n, allowed in (("dass21", "Q5 - DASS-21_", 21, [0, 1, 2, 3]), ("brief_resilience", "Q28 - BRS_", 6, [1, 2, 3, 4, 5]),
                                ("social_connectedness", "Q29 - SCS-R_", 20, [1, 2, 3, 4, 5, 6])):
        write("miller_2026_" + name, d, {f"{p}{i}": f"{p}{i}".split(" - ")[1] for i in range(1, n + 1)}, allowed, ["cov_age"])


if __name__ == "__main__":
    main()
