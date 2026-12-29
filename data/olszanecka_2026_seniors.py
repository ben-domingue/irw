#!/usr/bin/env python3
# Source: https://zenodo.org/records/18995995
# DOI: 10.5281/zenodo.18995995
# Olszanecka-Marmola, A., Marmola, M., & Niedbała, D. (2026). The Effect of Collective Narcissism, Populism and Trust of Older Adults on Conspiracy Mentality: Evidence from Poland [Data set]. Zenodo. https://doi.org/10.5281/zenodo.18995995
# Data: all_GV_1_2_wysłana_8.11.24.sav
# License: CC BY 4.0 (stated on the deposit)
# Codebook: none
# 379 people, second wave of a panel study. The item codes q9_1 and so on are the variable names @9.1 and so on. The first wave is in the file as scores only. Open answers on media are not used.
# The thermometer runs from -50 (cold) to 50 (warm).
# Item text: shipped for trust, thermometer and vote_motives (SPSS variable and value labels, Polish). Not shipped for wellbeing, nat_narcissism and populism, published scales with no grant found, nor for engagement, whose source is not stated and whose labels are damaged (the letters 'nie' are replaced by '2').
# PII: none in the file.
# id is the row position in the source file unless stated above; resp is as recorded unless stated above.

import hashlib
import os
import re
import sys
import urllib.request

import pandas as pd
import re

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from irw_validate._checks import run_qc  # noqa: E402

OUT = os.path.join(ROOT, "automated_finding", "irw_output")
CACHE = os.path.join(ROOT, "automated_finding", "runs", "raw_cache", "olszanecka_2026_seniors")
FILES = {
    'all_GV_1_2_wysłana_8.11.24.sav': ('https://zenodo.org/api/records/18995995/files/all_GV_1_2_wys%C5%82ana_8.11.24.sav/content',
        'a6b3956de7fd27a9c6a740005a6a0ef701ce74da6225a52e3739c68b448aecd2'),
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
    d = pd.read_spss(raw('all_GV_1_2_wysłana_8.11.24.sav'), convert_categoricals=False)
    d.columns = [re.sub(r"^@(\d+)\.(\d+)$", r"q\1_\2", c) for c in d.columns]
    assert len(d) == 379
    d["id"] = range(1, 380)
    d["cov_age"] = d["AGE_1"]
    d["cov_education"] = d["Education_1"]
    scales = {
        'wellbeing': ([f"q9_{i}" for i in range(1, 15)], 1, 6),
        'nat_narcissism': ([f"q13_{i}" for i in range(1, 6)], 1, 6),
        'populism': ([f"q15_{i}" for i in range(1, 5)], 1, 5),
        'trust': ([f"q16_{i}" for i in range(1, 10)], 1, 5),
        'thermometer': ([f"q17_{i}" for i in range(1, 8)], -50, 50),
        'engagement': ([f"q20_{i}" for i in range(1, 10)], 1, 5),
        'vote_motives': ([f"Motyw{i}" for i in range(1, 5)], 1, 5),
    }
    d["cov_repeated_row"] = repeated(d, [c for v in scales.values() for c in v[0]])
    covs = ['cov_age', 'cov_education', 'cov_repeated_row']
    for name, (items, lo, hi) in scales.items():
        write("olszanecka_2026_seniors_" + name, d, items, list(range(lo, hi + 1)), covs)


if __name__ == "__main__":
    main()
