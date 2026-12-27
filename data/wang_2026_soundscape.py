#!/usr/bin/env python3
# Source: https://doi.org/10.1371/journal.pone.0354957
# DOI: 10.1371/journal.pone.0354957
# Wang, H., Azizui, M. F. A., Liu, H., Hong, J., Zhou, P., & Yang, M. (2026). How soundscape shapes restorative experience in a world heritage site: The mediating role of cultural authenticity at Mount Emei, China. PLOS One, 21(8), e0354957. https://doi.org/10.1371/journal.pone.0354957
# Data: journal.pone.0354957.s002.csv
# License: CC BY 4.0 (stated in the article)
# Codebook: https://journals.plos.org/plosone/article/file?type=supplementary&id=10.1371/journal.pone.0354957.s001
# 502 visitors at ten sampling points. The article gives a seven-point scale, 1 strongly disagree to 7 strongly agree.
# Item text: shipped for authenticity, which was written for the study (the article's S1 Table, Chinese and English, with the item codes). Not shipped for perception and restorative experience, adapted from published scales with no grant found; the wording is in the same table, which writes REBA where the file has REBE.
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
CACHE = os.path.join(ROOT, "automated_finding", "runs", "raw_cache", "wang_2026_soundscape")
FILES = {
    'journal.pone.0354957.s002.csv': ('https://journals.plos.org/plosone/article/file?type=supplementary&id=10.1371/journal.pone.0354957.s002',
        'f559de9a73df84cf3e366567a9e8011b80337ee0e8e85219b6a0a9a1a4d20f07'),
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
    d = pd.read_csv(raw('journal.pone.0354957.s002.csv'))
    assert len(d) == 502
    d["id"] = range(1, 503)
    d["cov_location"] = d["Location"]
    scales = {
        'perception': ['SPP1', 'SPP2', 'SPP3', 'SPH1', 'SPH2', 'SPH3', 'SPE1', 'SPE2', 'SPE3'],
        'authenticity': ['CAOA1', 'CAOA2', 'CAOA3', 'CAEA1', 'CAEA2', 'CAEA3', 'CACC1', 'CACC2', 'CACC3'],
        'restorative': ['REBE1', 'REBE2', 'REBE3', 'REBE4', 'REF1', 'REF2', 'REF3', 'REF4', 'REE1', 'REE2', 'REE3', 'REE4', 'REC1', 'REC2', 'REC3', 'REC4'],
    }
    every = [c for v in scales.values() for c in v]
    covs = ['cov_location']
    for name, items in scales.items():
        write("wang_2026_soundscape_" + name, d, items, list(range(1, 8)), covs)


if __name__ == "__main__":
    main()
