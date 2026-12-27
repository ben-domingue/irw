#!/usr/bin/env python3
# Source: https://doi.org/10.1371/journal.pone.0344995
# DOI: 10.1371/journal.pone.0344995
# Jiang, X. (2026). Balancing benefits and challenges: Tourism’s associations with residents’ quality of life, solidarity, and support across development stages. PLOS One, 21(3), e0344995. https://doi.org/10.1371/journal.pone.0344995
# Data: journal.pone.0344995.s004.xls, journal.pone.0344995.s005.xls
# License: CC BY 4.0 (stated in the article)
# Codebook: https://journals.plos.org/plosone/article/file?type=supplementary&id=10.1371/journal.pone.0344995.s001
# 508 residents of Qingdao and 362 of Zhoushan, the same questionnaire. The columns va1 to va11 are scale means.
# Item text: shipped for all scales but emotional solidarity (the article's S1 Table, English, with the item codes; the survey was in Chinese). Emotional solidarity is a published scale (Woosnam) with no grant found.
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
CACHE = os.path.join(ROOT, "automated_finding", "runs", "raw_cache", "jiang_2026_residents")
FILES = {
    'journal.pone.0344995.s004.xls': ('https://journals.plos.org/plosone/article/file?type=supplementary&id=10.1371/journal.pone.0344995.s004',
        '83f24f7ec6c8dab0d9f152973bc4625883cbc7151d350af2f2a40af997ac0f21'),
    'journal.pone.0344995.s005.xls': ('https://journals.plos.org/plosone/article/file?type=supplementary&id=10.1371/journal.pone.0344995.s005',
        'aa90c1629c3076dd52fbe144578ee5d878212fc02a88593e57af80ae34924569'),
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
    d = pd.concat([pd.read_excel(raw('journal.pone.0344995.s004.xls')).assign(cov_study='Qingdao'), pd.read_excel(raw('journal.pone.0344995.s005.xls')).assign(cov_study='Zhoushan')], ignore_index=True)
    assert len(d) == 870
    d["id"] = range(1, 871)
    scales = {
        'positive_impact': [f"PPI{i}" for i in range(1, 7)],
        'negative_impact': [f"PNI{i}" for i in range(1, 7)],
        'quality_life': ['ML1', 'ML2', 'ML3', 'ML4', 'CY1', 'CY2', 'CY3', 'CY4', 'EL1', 'EL2', 'EL3', 'EL4', 'HS1', 'HS2', 'HS3', 'HS4'],
        'solidarity': ['WN1', 'WN2', 'WN3', 'WN4', 'EC1', 'EC2', 'EC3', 'EC4', 'EU1', 'EU2', 'EU3', 'EU4'],
        'attitude': [f"RA{i}" for i in range(1, 7)],
        'support': [f"SB{i}" for i in range(1, 5)],
    }
    every = [c for v in scales.values() for c in v]
    covs = ['cov_study']
    for name, items in scales.items():
        write("jiang_2026_residents_" + name, d, items, list(range(1, 6)), covs)


if __name__ == "__main__":
    main()
