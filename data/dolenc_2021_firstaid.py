#!/usr/bin/env python3
# Source: https://doi.org/10.1371/journal.pone.0255964
# DOI: 10.1371/journal.pone.0255964
# Dolenc, E., Slabe, D., & Kovačič, U. (2021). The needs and opportunities of older laypeople to acquire first aid skills. PLOS ONE, 16(10), e0255964. https://doi.org/10.1371/journal.pone.0255964
# Data: journal.pone.0255964.s002.xlsx
# License: CC BY 4.0 (stated in the article)
# Codebook: none
# 854 adults. Seven knowledge questions, 1 for the right answer and 0 for a wrong one or "I do not know"; the key is in the sheet LEGEND of the file, and the shares of right answers match Tables 2 and 3 of the article.
# Opinion and experience questions are left out: single questions with different answers. The sex column has no legend and is left out.
# Item text: shipped (English headings and answer lists in the file; the interviews were in Slovenian).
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
CACHE = os.path.join(ROOT, "automated_finding", "runs", "raw_cache", "dolenc_2021_firstaid")
FILES = {
    'journal.pone.0255964.s002.xlsx': ('https://journals.plos.org/plosone/article/file?type=supplementary&id=10.1371/journal.pone.0255964.s002',
        'eb53fb079b17d9444ce15947eaab5272c996d2aa1049ebd58fb8e29ae6101d4e'),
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
    d = pd.read_excel(raw('journal.pone.0255964.s002.xlsx'), sheet_name='DATA_PO')
    assert len(d) == 854
    d["id"] = range(1, 855)
    key = {"Q2 ": 1, "Q3 ": 3, "Q4 ": 1, "Q5A": 1, "Q5B": 1, "Q5C": 1, "Q5D": 2}
    for start, right in key.items():
        col = [c for c in d.columns if c.startswith(start)]
        assert len(col) == 1
        d[start.strip()] = (d[col[0]] == right).astype(float).where(d[col[0]].notna())
    d["cov_age_group"] = d["DEM_AGE"].map({30: "30 or younger", 45: "31-45", 60: "46-60", 99: "over 60"})
    write("dolenc_2021_firstaid", d, [k.strip() for k in key], [0, 1], ["cov_age_group"])


if __name__ == "__main__":
    main()
