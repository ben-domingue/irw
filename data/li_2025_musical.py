#!/usr/bin/env python3
# Source: https://doi.org/10.1371/journal.pone.0321689.s001
# DOI: 10.1371/journal.pone.0321689.s001
# Li, J., & Hu, Y. (2025). How does the audience return to the music theater? Exploring the influence of musical theater adaptation of Chinese nursery rhymes. PLOS One, 20(5), e0321689. https://doi.org/10.1371/journal.pone.0321689
# Data: pone.0321689.s001.xlsx
# License: CC BY 4.0 (PLOS ONE)
# Codebook: none
# 311 people. The sheet for analysis is used: 37 items in 11 scales. The other sheet holds 117 unnamed columns and is not used.
# The scale names are the paper's constructs. AE is read as affective reactions: it is the one code left when the other ten are matched.
# The deposit does not say which end of the scale is agreement.
# Item text: not shipped -- the file has codes only.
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
CACHE = os.path.join(ROOT, "automated_finding", "runs", "raw_cache", "li_2025_musical")
FILES = {
    'pone.0321689.s001.xlsx': ('https://ndownloader.figshare.com/files/54681437',
        'f821b61bb54fa72dce6add8cd675a06b9f11832118b281c3c550569296bfcf9d'),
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
    d = pd.read_excel(raw('pone.0321689.s001.xlsx'), sheet_name='分析数据')
    assert len(d) == 311
    d["id"] = range(1, 312)
    scales = {
        'price_perception': [f"PP{i}" for i in range(1, 4)],
        'lyric_adaptation': [f"LA{i}" for i in range(1, 4)],
        'melody_adaptation': [f"MA{i}" for i in range(1, 4)],
        'affective_reactions': [f"AE{i}" for i in range(1, 5)],
        'performer_emotions': [f"PE{i}" for i in range(1, 5)],
        'cognitive_reactions': [f"CR{i}" for i in range(1, 5)],
        'audience_expectations': [f"AEX{i}" for i in range(1, 4)],
        'scene_design': [f"SD{i}" for i in range(1, 4)],
        'audience_interaction': [f"AI{i}" for i in range(1, 5)],
        'satisfaction': [f"AS{i}" for i in range(1, 4)],
        'repurchase': [f"RI{i}" for i in range(1, 4)],
    }
    every = [c for v in scales.values() for c in v]
    d["cov_repeated_row"] = repeated(d, every)
    covs = ['cov_repeated_row']
    for name, items in scales.items():
        write("li_2025_musical_" + name, d, items, list(range(1, 6)), covs)


if __name__ == "__main__":
    main()
