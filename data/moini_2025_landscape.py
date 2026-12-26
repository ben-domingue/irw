#!/usr/bin/env python3
# Source: https://doi.org/10.6084/m9.figshare.29619203
# DOI: 10.6084/m9.figshare.29619203
# Moini, L. (2025). Questionnaire Results [Data set]. figshare. https://doi.org/10.6084/m9.figshare.29619203
# Data: results.csv
# License: CC BY 4.0 (stated on the deposit)
# Codebook: none
# 100 people with an architecture education rate how 53 design features of paths and landscapes affect the experience of space:
# negative, relatively negative, no effect, relatively positive, positive effect, coded 1 to 5. The item is the feature, as in the column header.
# Item text: not shipped -- the header names the feature; the question itself is not in the deposit.
# PII: none; the survey platform's response links and codes are not used.
# id is the row position in the source file unless stated above; resp is as recorded unless stated above.

import hashlib
import os
import sys
import urllib.request

import pandas as pd
import re

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from irw_validate._checks import run_qc  # noqa: E402

OUT = os.path.join(ROOT, "automated_finding", "irw_output")
CACHE = os.path.join(ROOT, "automated_finding", "runs", "raw_cache", "moini_2025_landscape")
FILES = {
    'results.csv': ('https://ndownloader.figshare.com/files/56462732',
        'c7c403e7cb13f091af96c1d46021a0a25a68fd113ec0770735c48d8c961b3937'),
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
    d = pd.read_csv(raw("results.csv"))
    d = d[d["ID"].notna()].copy()
    assert len(d) == 100
    d["id"] = range(1, 101)
    d["cov_age_group"] = d["Age"]
    d["cov_gender"] = d["Gender"].str.lower()
    d["cov_education"] = d["Architecture Education"]
    scale = {"Negative effect": 1, "Relatively negative effect": 2, "No effect": 3, "Relatively positive effect": 4, "Positive effect": 5}
    cols = list(d.columns[6:59])
    assert set(d[cols].stack().str.strip()) == set(scale)
    for c in cols:
        d[c] = d[c].str.strip().map(scale)
    items = {c: re.sub(r"\W+", "_", c.strip().lower()).strip("_") for c in cols}
    assert len(set(items.values())) == 53
    write("moini_2025_landscape_features", d, items, [1, 2, 3, 4, 5], ["cov_age_group", "cov_gender", "cov_education"])


if __name__ == "__main__":
    main()
