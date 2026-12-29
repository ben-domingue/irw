#!/usr/bin/env python3
# Source: https://doi.org/10.6084/m9.figshare.23264525
# DOI: 10.6084/m9.figshare.23264525
# Fatollahzadeh (2023). Persian form of the paranoia scale [Data set]. figshare. https://doi.org/10.6084/m9.figshare.23264525
# Data: spss.sav
# License: CC BY 4.0 (stated on the deposit)
# Codebook: none
# 470 Persian-speaking respondents; the deposit gives no sample description and no demographics.
# Five scales: SCL-90 (0-4), Self-Consciousness Scale (23 items, 0-4), DASS-21 (0-3), Rosenberg self-esteem (0-3), Paranoia Scale (20 items, 1-5).
# Reverse-worded items of the Self-Consciousness Scale (3, 9, 12) are as answered. Self-esteem items 6-10 are negatively worded but correlate
# positively with 1-5, and the file's total is their plain sum, so they are deposited reversed; they are turned back to the answer given, 3 - x.
# Totals are left out.
# cov_repeated_row marks later rows that repeat an earlier row's answers to all items of the tables below.
# Item text: RSES shipped in Persian (variable labels) with the original English; DASS-21 shipped in the official English (the Persian translation's rights
# are not established). SCL-90, Self-Consciousness Scale and Paranoia Scale not shipped -- Persian wording is in the variable labels, no grant located. No
# value labels.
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
CACHE = os.path.join(ROOT, "automated_finding", "runs", "raw_cache", "fatollahzadeh_2023_battery")
FILES = {
    'spss.sav': ('https://ndownloader.figshare.com/files/41004281',
        '4f21ba2c1da8bd637e9a46cd2d8de05d8a455148f10928f1a3c29f909b6b6ef2'),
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
    import pyreadstat
    d, _ = pyreadstat.read_sav(raw("spss.sav"))
    assert len(d) == 470
    d = d.copy()
    d["id"] = range(1, 471)
    sets = {"scl90": ([f"SCL{i}" for i in range(1, 91)], range(5)), "scs": ([f"self{i}" for i in range(1, 24)], range(5)),
            "dass21": ([f"DASS{i}" for i in range(1, 22)], range(4)), "rses": ([f"esteem{i}" for i in range(1, 11)], range(4)),
            "paranoia_scale": ([f"para{i}" for i in range(1, 21)], range(1, 6))}
    ALL = [c for cols, _ in sets.values() for c in cols]
    d["cov_repeated_row"] = repeated(d, ALL)
    for name, (cols, allowed) in sets.items():
        write(f"fatollahzadeh_2023_{name}", d, cols, list(allowed), ["cov_repeated_row"],
              undo=[f"esteem{i}" for i in range(6, 11)] if name == "rses" else [], top=3)


if __name__ == "__main__":
    main()
