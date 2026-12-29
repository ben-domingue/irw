#!/usr/bin/env python3
# Source: https://doi.org/10.1371/journal.pone.0357599
# DOI: 10.1371/journal.pone.0357599
# Zhu, J., & Liu, A. (2026). The mechanism of fashion consciousness influencing Gen Z’s Willingness to continue using slow fashion apparel in a sustainable context. PLOS One, 21(9), e0357599. https://doi.org/10.1371/journal.pone.0357599
# Data: journal.pone.0357599.s002.xlsx
# License: CC BY 4.0 (stated in the article)
# Codebook: none
# 311 people who passed the attention check. The code in each heading is the item.
# Item text: not shipped -- the deposit holds item codes only, no wording.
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
CACHE = os.path.join(ROOT, "automated_finding", "runs", "raw_cache", "zhu_2026_slowfashion")
FILES = {
    'journal.pone.0357599.s002.xlsx': ('https://journals.plos.org/plosone/article/file?type=supplementary&id=10.1371/journal.pone.0357599.s002',
        '7b244b4a4263819ffe80a163c7fb311fbc8f4c2675f0d95d615aa6421a9eaa2c'),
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
    d = pd.read_excel(raw('journal.pone.0357599.s002.xlsx'))
    d = d.rename(columns={c: str(c).split("\u3001")[1].strip() for c in d.columns if "\u3001" in str(c)})
    assert len(d) == 311
    d["id"] = range(1, 312)
    scales = {
        'personal': [f"PFC{i}" for i in range(1, 5)],
        'social': [f"SFC{i}" for i in range(1, 5)],
        'aesthetic': [f"AV{i}" for i in range(1, 5)],
        'emotional': [f"EV{i}" for i in range(1, 5)],
        'social_value': [f"SV{i}" for i in range(1, 5)],
        'green': [f"GV{i}" for i in range(1, 5)],
        'continue': [f"CUI{i}" for i in range(1, 5)],
    }
    every = [c for v in scales.values() for c in v]
    covs = []
    for name, items in scales.items():
        write("zhu_2026_slowfashion_" + name, d, items, list(range(1, 8)), covs)


if __name__ == "__main__":
    main()
