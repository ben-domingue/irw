#!/usr/bin/env python3
# Source: https://doi.org/10.1371/journal.pone.0137799
# DOI: 10.1371/journal.pone.0137799
# Maeder, E. M., & Yamamoto, S. (2015). Culture in the Courtroom: Ethnocentrism and Juror Decision-Making. PLOS ONE, 10(9), e0137799. https://doi.org/10.1371/journal.pone.0137799
# Data: journal.pone.0137799.s001.sav
# License: CC BY 4.0 (stated in the article)
# Codebook: none
# 198 people. Items 3, 4, 7, 8, 12, 14, 15 and 16 speak against ethnocentrism but correlate positively with the others, so the deposit stores them reversed; they are returned to the answer given. The biculturalism scale was answered by fewer than 100 people.
# Item text: not shipped -- the SPSS labels hold the wording, a published ethnocentrism scale with no grant found.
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
CACHE = os.path.join(ROOT, "automated_finding", "runs", "raw_cache", "maeder_2015_juror")
FILES = {
    'journal.pone.0137799.s001.sav': ('https://journals.plos.org/plosone/article/file?type=supplementary&id=10.1371/journal.pone.0137799.s001',
        'c288961d33cc8e2e68dabcd14c19e716696074ae88a580f7cc133f56ec4a3213'),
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
    d = pd.read_spss(raw('journal.pone.0137799.s001.sav'), convert_categoricals=False)
    assert len(d) == 198
    d["id"] = range(1, 199)
    d["cov_age"] = d['age']
    scales = {
        'ethnocentrism': [f"Ethno_{i}" for i in range(1, 17)],
    }
    every = [c for v in scales.values() for c in v]
    covs = ['cov_age']
    undo = {'ethnocentrism': ['Ethno_3', 'Ethno_4', 'Ethno_7', 'Ethno_8', 'Ethno_12', 'Ethno_14', 'Ethno_15', 'Ethno_16']}  # stored as 6 minus the answer
    for name, items in scales.items():
        write("maeder_2015_juror_" + name, d, items, list(range(1, 6)), covs, undo=undo.get(name, ()), top=6)


if __name__ == "__main__":
    main()
