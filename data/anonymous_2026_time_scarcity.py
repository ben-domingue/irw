#!/usr/bin/env python3
# Source: https://zenodo.org/records/24912872
# DOI: 10.5281/zenodo.24912872
# Anonymous (2026). Time scarcity increases self-instrumentality through materialism [Data set]. Zenodo. https://doi.org/10.5281/zenodo.24912872
# Data: Study1.csv, Study2.csv, Study3.csv, Study4a.csv, Study4b.csv
# License: CC BY 4.0 (stated on the deposit)
# Codebook: none
# Five studies; the deposit names no author. ids are the study number times 1000 plus the row.
# self_instrumentality: 8 items, 1-7, studies 1, 2, 3 and 4b. SELF_INSTR1-8 and SI1-8 are the same items under two names and are coded SI1-SI8.
# time_scarcity: 9 items, 1-7, study 1. materialism: 9 items, 1-7, studies 3 and 4a.
# treat is 1 in the condition with higher answers to the manipulation checks (Group = 1); study 1 has no groups.
# Items ending in R are worded the other way and are as answered (they correlate negatively with the rest); the R is kept in the code.
# Study 4a's five SC items are left out: the deposit does not say what they are.
# Item text: not shipped -- item codes only.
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
CACHE = os.path.join(ROOT, "automated_finding", "runs", "raw_cache", "anonymous_2026_time_scarcity")
FILES = {
    'Study1.csv': ('https://zenodo.org/api/records/24912872/files/Study1.csv/content',
        '13c2ca2c777d507f8bc135ef99ee2a7b27499b6d60b3b2bf58d22267ca85164d'),
    'Study2.csv': ('https://zenodo.org/api/records/24912872/files/Study2.csv/content',
        'aa4c9d8c6f9f99812c0b0a2a7e7409db927deed9c3cfa897f2ec27c8e0dae3f3'),
    'Study3.csv': ('https://zenodo.org/api/records/24912872/files/Study3.csv/content',
        '2328ea64de8672f7e31af0f7f22117ad12cf4cd9c442cc2ca331560c4807e207'),
    'Study4a.csv': ('https://zenodo.org/api/records/24912872/files/Study4a.csv/content',
        '3c85bb1136639f316453aa8ff08040304fd42ad18365587fe5a4b12850c2422a'),
    'Study4b.csv': ('https://zenodo.org/api/records/24912872/files/Study4b.csv/content',
        'd5a79e40925c8d70f2dfca3b17056abf8abdfb5c49b3ee6a25bae4d7182033e4'),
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
    for k, s in enumerate(("1", "2", "3", "4a", "4b"), 1):
        x = pd.read_csv(raw(f"Study{s}.csv"))
        x.columns = [c.upper() if c.upper() in ("GROUP", "GENDER", "AGE") else c.replace("SELF_INSTR", "SI") for c in x.columns]
        x["id"] = k * 1000 + 1 + pd.RangeIndex(len(x))
        x["cov_study"] = s
        parts.append(x)
    d = pd.concat(parts, ignore_index=True)
    assert len(d) == 958
    d["treat"] = d["GROUP"].astype("Int64")
    d["cov_age"] = d["AGE"]
    covs = ["cov_study", "cov_age"]
    write("anonymous_2026_self_instrumentality", d[d["cov_study"] != "4a"], [f"SI{i}" for i in range(1, 9)], [1, 2, 3, 4, 5, 6, 7], ["treat"] + covs)
    write("anonymous_2026_time_scarcity", d[d["cov_study"] == "1"], [f"TIME{i}" + "R" * (i == 5) for i in range(1, 10)], [1, 2, 3, 4, 5, 6, 7], ["cov_age"])
    write("anonymous_2026_materialism", d[d["cov_study"].isin(["3", "4a"])], [f"M{i}" + "R" * (i == 4) for i in range(1, 10)], [1, 2, 3, 4, 5, 6, 7], ["treat"] + covs)


if __name__ == "__main__":
    main()
