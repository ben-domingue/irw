#!/usr/bin/env python3
# Source: https://doi.org/10.1371/journal.pone.0298388
# DOI: 10.1371/journal.pone.0298388
# Han, T., Han, J., Liu, J., & Li, W. (2024). Effect of emotional factors on purchase intention in live streaming marketing of agricultural products: A moderated mediation model. PLOS ONE, 19(4), e0298388. https://doi.org/10.1371/journal.pone.0298388
# Data: journal.pone.0298388.s003.xlsx
# License: CC BY 4.0 (stated in the article)
# Codebook: none
# 365 people who had watched live streams selling farm products; the sheet with the valid answers is used.
# Item text: not shipped -- the scales are adapted from published ones, with no grant found; the Chinese wording is in the column headings of the file.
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
CACHE = os.path.join(ROOT, "automated_finding", "runs", "raw_cache", "han_2024_livestream")
FILES = {
    'journal.pone.0298388.s003.xlsx': ('https://journals.plos.org/plosone/article/file?type=supplementary&id=10.1371/journal.pone.0298388.s003',
        '4ccd9c094b9d64889294618c1e7f8bb1165865d98e4abbb6e23d170a4eb166e1'),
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
    d = pd.read_excel(raw('journal.pone.0298388.s003.xlsx'), sheet_name='有效样本')
    assert len(d) == 365
    d["id"] = range(1, 366)
    d["cov_sex"] = d[[c for c in d.columns if "您的性别" in c][0]].map({1: "male", 2: "female"})
    for name, stem, n in [('farming', '三农情怀', 4), ('interactivity', '互动性', 4), ('presence', '临场感', 4), ('trust', '信任', 5), ('resonance', '共鸣', 4), ('purchase', '购买意愿', 4)]:
        c = [k for k in d.columns if k.startswith(stem)]
        assert len(c) == n and [k[len(stem)] for k in c] == [str(i) for i in range(1, n + 1)], stem
        write("han_2024_livestream_" + name, d, {k: f"{name}_{i}" for i, k in enumerate(c, 1)}, list(range(1, 8)), ["cov_sex"])


if __name__ == "__main__":
    main()
