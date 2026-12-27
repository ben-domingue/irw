#!/usr/bin/env python3
# Source: https://doi.org/10.1371/journal.pone.0315494
# DOI: 10.1371/journal.pone.0315494
# Cao, J., Abu Mansor, N. N., & Li, J. (2024). Impact of work competencies on job performance among university counsellors. PLOS ONE, 19(12), e0315494. https://doi.org/10.1371/journal.pone.0315494
# Data: journal.pone.0315494.s001.xlsx
# License: CC BY 4.0 (stated in the article)
# Codebook: none
# 297 counsellors. About one row in six gives the same answer to every item.
# Item text: not shipped -- no wording in the file, the article or its supplements; both scales are adapted from published ones.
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
CACHE = os.path.join(ROOT, "automated_finding", "runs", "raw_cache", "cao_2024_counsellors")
FILES = {
    'journal.pone.0315494.s001.xlsx': ('https://journals.plos.org/plosone/article/file?type=supplementary&id=10.1371/journal.pone.0315494.s001',
        '56da064b99909903da2c17903f5fd422579293c736e20ebb55cdf1eca213f088'),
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
    d = pd.read_excel(raw('journal.pone.0315494.s001.xlsx'))
    assert len(d) == 297
    d["id"] = range(1, 298)
    scales = {
        'competency': ['KNO1', 'KNO2', 'KNO3', 'KNO4', 'KNO5', 'KNO6', 'KNO7', 'SKI1', 'SKI2', 'SKI3', 'SKI4', 'SKI5', 'SKI6', 'SKI7', 'SKI8', 'SKI9', 'SKI10', 'SKI11', 'SKI12', 'SKI13', 'CON1', 'CON2', 'CON3', 'CON4', 'CON5', 'CON6', 'TRA1', 'TRA2', 'TRA3', 'TRA4', 'TRA5', 'TRA6', 'TRA7', 'TRA8', 'TRA9', 'TRA10', 'MOT1', 'MOT2', 'MOT3', 'MOT4', 'MOT5', 'MOT6'],
        'performance': [f"PER{i}" for i in range(1, 28)],
    }
    every = [c for v in scales.values() for c in v]
    covs = []
    for name, items in scales.items():
        write("cao_2024_counsellors_" + name, d, items, list(range(1, 6)), covs)


if __name__ == "__main__":
    main()
