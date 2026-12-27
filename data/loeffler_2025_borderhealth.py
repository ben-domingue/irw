#!/usr/bin/env python3
# Source: https://doi.org/10.1371/journal.pone.0316105
# DOI: 10.1371/journal.pone.0316105
# Loeffler, L. A. K., Lambert, S. I., Bouché, L., Klasen, M., Sopka, S., Vogt, L., & COMPAS Consortium (2025). Close to the border—Resilience in healthcare in a European border region: Findings of a needs analysis. PLOS ONE, 20(1), e0316105. https://doi.org/10.1371/journal.pone.0316105
# Data: journal.pone.0316105.s001.xlsx
# License: CC BY 4.0 (stated in the article)
# Codebook: none
# 481 people. The second row of the sheet holds the German wording. -9 is a missing answer and is dropped. The Resilience at Work scale is stored as 1-7 and printed as 0-6 in the article; the PHQ-4 is stored as 1-4 for the usual 0-3.
# Items worded the other way round are not turned around.
# Item text: shipped for the PHQ-4 (German wording in the file; free to use) and the stressors (written for the study). Not shipped for the Brief Resilience Scale, the Resilience at Work scale and the Benchmark Resilience Tool, published instruments with no grant found; their German wording is in the file.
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
CACHE = os.path.join(ROOT, "automated_finding", "runs", "raw_cache", "loeffler_2025_borderhealth")
FILES = {
    'journal.pone.0316105.s001.xlsx': ('https://journals.plos.org/plosone/article/file?type=supplementary&id=10.1371/journal.pone.0316105.s001',
        '42108a86b80dc2483985d19b77f774ae82159fd351a4dfc3a079f71a07d3303d'),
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
    d = pd.read_excel(raw('journal.pone.0316105.s001.xlsx'))
    d = d.iloc[1:].reset_index(drop=True)  # the first data row holds the wording
    assert len(d) == 481
    d["id"] = range(1, 482)
    d["cov_country"] = d["DP01"].map({1: "Belgium", 3: "Germany"})
    for name, start, n, top in (("brs", "RE01_", 6, 5), ("phq4", "RE02_", 4, 4), ("raw", "RE07_", 20, 7), ("brt", "RE08_", 13, 8), ("stressors", "RE09_", 15, 6)):
        items = [c for c in d.columns if c.startswith(start)]
        assert len(items) == n, (name, items)
        write("loeffler_2025_borderhealth_" + name, d, items, list(range(1, top + 1)), ["cov_country"])


if __name__ == "__main__":
    main()
