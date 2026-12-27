#!/usr/bin/env python3
# Source: https://doi.org/10.1371/journal.pone.0343558
# DOI: 10.1371/journal.pone.0343558
# Wang, D., & Ning, X. (2026). Factors influencing intra-group data sharing in China’s central state-owned enterprises: An information ecology perspective. PLOS One, 21(2), e0343558. https://doi.org/10.1371/journal.pone.0343558
# Data: journal.pone.0343558.s002.xlsx
# License: CC BY 4.0 (stated in the article)
# Codebook: https://journals.plos.org/plosone/article/file?type=supplementary&id=10.1371/journal.pone.0343558.s001
# 478 employees, 32 items in ten scales, in the order of the article's model.
# Item text: not shipped -- each scale is adapted from a published article with no grant found; the English wording is in the article's S1 file, with the item codes.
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
CACHE = os.path.join(ROOT, "automated_finding", "runs", "raw_cache", "wang_2026_datasharing")
FILES = {
    'journal.pone.0343558.s002.xlsx': ('https://journals.plos.org/plosone/article/file?type=supplementary&id=10.1371/journal.pone.0343558.s002',
        '09ddadc15e23d9c3672aba1c2540fdd21f3fef4f67af02b8bfb9e54c8940ac7d'),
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
    d = pd.read_excel(raw('journal.pone.0343558.s002.xlsx'))
    assert len(d) == 478
    d["id"] = range(1, 479)
    d["cov_education"] = d["Education Level"].astype(str).str[3:]
    scales = {
        'relationship': [f"RS{i}" for i in range(1, 5)],
        'data_literacy': [f"DL{i}" for i in range(1, 5)],
        'data_quality': [f"DQ{i}" for i in range(1, 4)],
        'data_culture': [f"DC{i}" for i in range(1, 4)],
        'norms': [f"IN{i}" for i in range(1, 4)],
        'integration': [f"PI{i}" for i in range(1, 4)],
        'security': [f"PS{i}" for i in range(1, 4)],
        'attitude': [f"SA{i}" for i in range(1, 4)],
        'intention': [f"SW{i}" for i in range(1, 4)],
        'behavior': [f"SB{i}" for i in range(1, 4)],
    }
    every = [c for v in scales.values() for c in v]
    covs = ['cov_education']
    for name, items in scales.items():
        write("wang_2026_datasharing_" + name, d, items, list(range(1, 8)), covs)


if __name__ == "__main__":
    main()
