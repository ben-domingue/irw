#!/usr/bin/env python3
# Source: https://doi.org/10.1371/journal.pone.0284763
# DOI: 10.1371/journal.pone.0284763
# Mitima-Verloop, H. B., Mooren, T. T. M., & Boelen, P. A. (2023). Kindled emotions: Commemoration and the importance of meaning making, support and recognition. PLOS ONE, 18(4), e0284763. https://doi.org/10.1371/journal.pone.0284763
# Data: journal.pone.0284763.s001.sav
# License: CC BY 4.0 (stated in the article)
# Codebook: none
# 307 people (S1 file; the S2 file is a small control study and is not used) rated ten emotions before (wave 1) and after (wave 2) watching the broadcast, on a line from 0 (not at all) to 100 (a lot). The order of the emotions differs between the two times; the columns are matched by their SPSS labels, and the item code is the emotion.
# Item text: not shipped -- the item code is the adjective.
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
CACHE = os.path.join(ROOT, "automated_finding", "runs", "raw_cache", "mitima_2023_commemoration")
FILES = {
    'journal.pone.0284763.s001.sav': ('https://journals.plos.org/plosone/article/file?type=supplementary&id=10.1371/journal.pone.0284763.s001',
        '213944770581269b5f97613ff93855742954e8c0e10bee33588d430217578217'),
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
    d = pd.read_spss(raw('journal.pone.0284763.s001.sav'), convert_categoricals=False)
    before = ['angry', 'afraid', 'inspired', 'sad', 'happy', 'ashamed', 'concentrating', 'proud', 'downhearted', 'calm']
    after = ['calm', 'ashamed', 'happy', 'afraid', 'inspired', 'sad', 'concentrating', 'angry', 'downhearted', 'proud']
    d = d.rename(columns={**{f"T0_Emotions_{i + 1}": "T0_" + w for i, w in enumerate(before)}, **{f"T1_Emotions_{i + 1}": "T1_" + w for i, w in enumerate(after)}})
    assert len(d) == 307
    d["id"] = range(1, 308)
    d["cov_sex"] = d["Gender"].map({0: "male", 1: "female"})
    d["cov_age"] = d['Age']
    scales = {
        'emotions': (['afraid', 'angry', 'ashamed', 'calm', 'concentrating', 'downhearted', 'happy', 'inspired', 'proud', 'sad'], 0, 100),
    }
    every = [c for v in scales.values() for c in v[0]]
    covs = ['cov_sex', 'cov_age']
    rows = []
    for w, tag in ((1, "T0_"), (2, "T1_")):
        x = d[["id"] + covs + [tag + c for c in every]].copy()
        x.columns = ["id"] + covs + every
        x["wave"] = w
        rows.append(x)
    d = pd.concat(rows, ignore_index=True)
    covs = ["wave"] + covs
    for name, (items, lo, hi) in scales.items():
        write("mitima_2023_commemoration_" + name, d, items, list(range(lo, hi + 1)), covs)


if __name__ == "__main__":
    main()
