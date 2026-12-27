#!/usr/bin/env python3
# Source: https://doi.org/10.1371/journal.pone.0198761
# DOI: 10.1371/journal.pone.0198761
# Reckers-Droog, V., van Exel, J., & Brouwer, W. (2018). Who should receive treatment? An empirical enquiry into the relationship between societal views and preferences concerning healthcare priority setting. PLOS ONE, 13(6), e0198761. https://doi.org/10.1371/journal.pone.0198761
# Data: journal.pone.0198761.s002.txt
# License: CC BY 4.0 (stated in the article)
# Codebook: none
# 261 people. 1 completely disagree to 7 completely agree. The panel's respondent number is replaced by the row position. The scenario choices are not used.
# Item text: not shipped -- Table 1 of the article prints the 14 statements in another order than the file. Published means and the view assignment settle ten; Q1_1, Q1_3, Q1_4 and Q1_6 fit several orders.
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
CACHE = os.path.join(ROOT, "automated_finding", "runs", "raw_cache", "reckersdroog_2018_priorities")
FILES = {
    'journal.pone.0198761.s002.txt': ('https://journals.plos.org/plosone/article/file?type=supplementary&id=10.1371/journal.pone.0198761.s002',
        'f6ec57049bc4eae21d4fb71516f7064ec499ef46a857eca1058984c56474c41c'),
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
    d = pd.read_csv(raw('journal.pone.0198761.s002.txt'), sep=";", encoding="utf-8-sig")
    assert len(d) == 261
    d["id"] = range(1, 262)
    d["cov_age"] = d["lft"]
    scales = {
        'views': ([f"Q1_{i}" for i in range(1, 15)], 1, 7),
    }
    covs = ['cov_age']
    for name, (items, lo, hi) in scales.items():
        write("reckersdroog_2018_priorities_" + name, d, items, list(range(lo, hi + 1)), covs)


if __name__ == "__main__":
    main()
