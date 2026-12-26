#!/usr/bin/env python3
# Source: https://zenodo.org/records/19205479
# DOI: 10.5281/zenodo.19205479
# Wondim, G. M. (2026). Magnitude, trajectory, and determinants of antenatal depressive symptoms in Adama Town and East Shewa Zone, Ethiopia: Evidence from a prospective longitudinal eCohort survey [Data set]. Zenodo. https://doi.org/10.5281/zenodo.19205479
# Data: Dataset_v2.dta
# License: CC BY 4.0 (stated on the deposit)
# Codebook: https://zenodo.org/api/records/19205479/files/Statistical%20analysis%20code.do/content
# Pregnant women in Adama and East Shewa, Ethiopia, 933 people. PHQ-9, 0 none of the days to 3 nearly every day.
# Wave 1 is the interview at the first antenatal visit (m1_phq9a-i); waves 2 to 8 are follow-up calls 1 to 7 (m2_205a-i_r1 to _r7), which end when the pregnancy does. Item codes are phq9a to phq9i at every wave.
# The file repeats each woman on seven rows; one row each is used. Facility, dates and all other health questions are left out.
# Item text: shipped (PHQ-9, public domain; English variable and value labels).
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
CACHE = os.path.join(ROOT, "automated_finding", "runs", "raw_cache", "wondim_2026_phq9")
FILES = {
    'Dataset_v2.dta': ('https://zenodo.org/api/records/19205479/files/Dataset_v2.dta/content',
        '02fa45e8940a8659a08dc6cd25d01ccdfab16569c258d14edee632663825d66d'),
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
    d = pd.read_stata(raw("Dataset_v2.dta"), convert_categoricals=False)
    letters = "abcdefghi"
    cols = [f"m1_phq9{a}" for a in letters] + [f"m2_205{a}_r{r}" for r in range(1, 8) for a in letters]
    assert d.groupby("idn")[cols].nunique().max().max() == 1
    d = d.groupby("idn", as_index=False)[cols].first()
    assert len(d) == 933
    d["id"] = range(1, 934)
    parts = []
    for w in range(1, 9):
        src = {(f"m1_phq9{a}" if w == 1 else f"m2_205{a}_r{w - 1}"): f"phq9{a}" for a in letters}
        x = d[["id"] + list(src)].rename(columns=src)
        x["wave"] = w
        parts.append(x)
    write("wondim_2026_phq9", pd.concat(parts, ignore_index=True), [f"phq9{a}" for a in letters], [0, 1, 2, 3], ["wave"])


if __name__ == "__main__":
    main()
