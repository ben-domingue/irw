#!/usr/bin/env python3
# Source: https://doi.org/10.1371/journal.pone.0175243
# DOI: 10.1371/journal.pone.0175243
# Hosaka, T., Sugimoto, K., & Numata, S. (2017). Effects of childhood experience with nature on tolerance of urban residents toward hornets and wild boars in Japan. PLOS ONE, 12(4), e0175243. https://doi.org/10.1371/journal.pone.0175243
# Data: journal.pone.0175243.s003.csv
# License: CC BY 4.0 (stated in the article)
# Codebook: https://journals.plos.org/plosone/article/file?type=supplementary&id=10.1371/journal.pone.0175243.s001
# 1,030 residents. The item code gives the scenario (1 to 3, more severe) and the measure (m1 to m5).
# Item text: shipped (the article's S1 Table is the questionnaire and prints the item codes).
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
CACHE = os.path.join(ROOT, "automated_finding", "runs", "raw_cache", "hosaka_2017_wildlife")
FILES = {
    'journal.pone.0175243.s003.csv': ('https://journals.plos.org/plosone/article/file?type=supplementary&id=10.1371/journal.pone.0175243.s003',
        'bd71a4fb6c56070ad2e72855e6473403b98649b5e584b098f783477b646fab76'),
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
    d = pd.read_csv(raw('journal.pone.0175243.s003.csv'))
    assert len(d) == 1030
    d["id"] = range(1, 1031)
    d["cov_age"] = d['Q7']
    scales = {
        'nature_childhood': ['Q1-1', 'Q1-2', 'Q1-3', 'Q1-4', 'Q2-1', 'Q2-2', 'Q2-3', 'Q2-4', 'Q2-5'],
        'hornets': ['H1-m1', 'H1-m2', 'H1-m3', 'H1-m4', 'H1-m5', 'H2-m1', 'H2-m2', 'H2-m3', 'H2-m4', 'H2-m5', 'H3-m1', 'H3-m2', 'H3-m3', 'H3-m4', 'H3-m5'],
        'boar': ['B1-m1', 'B1-m2', 'B1-m3', 'B1-m4', 'B1-m5', 'B2-m1', 'B2-m2', 'B2-m3', 'B2-m4', 'B2-m5', 'B3-m1', 'B3-m2', 'B3-m3', 'B3-m4', 'B3-m5'],
    }
    every = [c for v in scales.values() for c in v]
    covs = ['cov_age']
    for name, items in scales.items():
        write("hosaka_2017_wildlife_" + name, d, items, list(range(1, 6)), covs)


if __name__ == "__main__":
    main()
