#!/usr/bin/env python3
# Source: https://doi.org/10.1371/journal.pone.0317229
# DOI: 10.1371/journal.pone.0317229
# Wu, X. (2025). Beauty of symmetry ‐ The impact of logo symmetry on perceived product quality. PLOS ONE, 20(1), e0317229. https://doi.org/10.1371/journal.pone.0317229
# Data: journal.pone.0317229.s002.xlsx, journal.pone.0317229.s004.xlsx, journal.pone.0317229.s005.xlsx
# License: CC BY 4.0 (stated in the article)
# Codebook: none
# Three online experiments with adults in China (cov_study is the number of the supplementary file). People saw a symmetrical (treat = 1) or an asymmetrical (0) logo and rated the product, 1 to 7.
# The article says four quality questions were asked; the files have three. Stability was asked in one experiment only.
# Item text: not shipped -- the scales are published ones or adapted from them, with no grant found; the file holds item codes only.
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
CACHE = os.path.join(ROOT, "automated_finding", "runs", "raw_cache", "wu_2025_logosymmetry")
FILES = {
    'journal.pone.0317229.s002.xlsx': ('https://journals.plos.org/plosone/article/file?type=supplementary&id=10.1371/journal.pone.0317229.s002',
        '6c687a5b4192ca1ef77063bbb357b0ace50fd61a7316e565041ef0473430d93e'),
    'journal.pone.0317229.s004.xlsx': ('https://journals.plos.org/plosone/article/file?type=supplementary&id=10.1371/journal.pone.0317229.s004',
        '681670135726d192802c876aa93cfc4e525ea4824ceaa6fd46043e152d2f5991'),
    'journal.pone.0317229.s005.xlsx': ('https://journals.plos.org/plosone/article/file?type=supplementary&id=10.1371/journal.pone.0317229.s005',
        '780729479b6027f89ce5215b12ac8829b161fcf5d1c10bf7b860889c2518e335'),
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
    parts = []
    for f in sorted(FILES):
        x = pd.read_excel(raw(f)).rename(columns=lambda c: str(c).strip())
        x["cov_study"] = f.split(".")[3].upper()
        x["treat"] = pd.to_numeric(x[[c for c in x.columns if c.startswith("Logo symmetry")][0]], errors="coerce")
        parts.append(x.dropna(subset=["treat", "Perceived Quality_1"]))
    d = pd.concat(parts, ignore_index=True)
    assert d["cov_study"].value_counts().to_dict() == {"S005": 199, "S004": 168, "S002": 132}, d["cov_study"].value_counts()
    d["treat"] = d["treat"].astype(int)
    d["id"] = range(1, len(d) + 1)
    write("wu_2025_logosymmetry_quality", d, [f"Perceived Quality_{i}" for i in (1, 2, 3)], list(range(1, 8)), ["treat", "cov_study"])
    write("wu_2025_logosymmetry_stability", d, [f"Perceived Stability_{i}" for i in (1, 2, 3)], list(range(1, 8)), ["treat", "cov_study"])


if __name__ == "__main__":
    main()
