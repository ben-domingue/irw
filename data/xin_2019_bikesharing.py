#!/usr/bin/env python3
# Source: https://doi.org/10.1371/journal.pone.0210964
# DOI: 10.1371/journal.pone.0210964
# Xin, Z., Liang, M., Zhanyou, W., & Hua, X. (2019). Psychosocial factors influencing shared bicycle travel choices among Chinese: An application of theory planned behavior. PLOS ONE, 14(1), e0210964. https://doi.org/10.1371/journal.pone.0210964
# Data: journal.pone.0210964.s019.xls
# License: CC BY 4.0 (stated in the article)
# Codebook: none
# 315 people. Item codes are the order of the columns within a scale.
# Item text: not shipped -- the scales are adapted from published ones, with no grant found; the English wording is in the column headings of the file.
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
CACHE = os.path.join(ROOT, "automated_finding", "runs", "raw_cache", "xin_2019_bikesharing")
FILES = {
    'journal.pone.0210964.s019.xls': ('https://journals.plos.org/plosone/article/file?type=supplementary&id=10.1371/journal.pone.0210964.s019',
        'c6e082db5b4a9229861e5a00dd8e89bdfb4d2587b934c3ea81d466993e88f39a'),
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
    d = pd.read_excel(raw('journal.pone.0210964.s019.xls'))
    assert len(d) == 315
    cols = list(d.columns)
    d["id"] = range(1, 316)
    d["cov_gender_code"] = d["Your gender"]
    starts = {4: "Shared bicycle has become my natural choice", 7: "It is easy to learn", 11: "The people who are most important", 14: "It makes sense", 17: "I want to use", 20: "I've used a shared bicycle"}
    for i, s in starts.items():
        assert cols[i].strip().startswith(s), (i, cols[i])
    for name, idx in [("habit", [4, 5, 6]), ("control", [7, 8, 9, 10]), ("norms", [11, 12, 13]), ("attitude", [14, 15, 16]), ("intention", [17, 18, 19]), ("use", [20, 21, 22])]:
        write("xin_2019_bikesharing_" + name, d, {cols[j]: f"{name}_{i}" for i, j in enumerate(idx, 1)}, list(range(1, 8)), ["cov_gender_code"])


if __name__ == "__main__":
    main()
