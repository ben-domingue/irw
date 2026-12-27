#!/usr/bin/env python3
# Source: https://zenodo.org/records/13754357
# DOI: 10.5281/zenodo.13754357
# Ozturkcan, S. (2024). Dataset on Academics' Work and Well-being During the COVID-19 Pandemic [Data set]. Zenodo. https://doi.org/10.5281/zenodo.13754357
# Data: data_covid-19.xlsx
# License: CC BY 4.0 (stated on the deposit)
# Codebook: none
# Academics surveyed online on 10-20 June 2020, 273 people of whom 201 finished. Four blocks answered 1 not at all, 2 little, 3 much:
# ability to work, 4 items; relationships, 9 items; routines, 7 items; satisfaction with working conditions, 8 items.
# The item code is the end of the column heading; the full headings are in the item text table. Countries are left out.
# Item text: shipped (column headings).
# PII: none in the file.
# id is the row position in the source file unless stated above; resp is as recorded unless stated above.

import hashlib
import os
import re
import sys
import urllib.request

import pandas as pd

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from irw_validate._checks import run_qc  # noqa: E402

OUT = os.path.join(ROOT, "automated_finding", "irw_output")
CACHE = os.path.join(ROOT, "automated_finding", "runs", "raw_cache", "ozturkcan_2024_academics_covid")
FILES = {
    'data_covid-19.xlsx': ('https://zenodo.org/api/records/13754357/files/data%20covid-19.xlsx/content',
        '7045cdc162b865b91228f1a2546ac195bf0889d5ef512dc19263076ad953e7a0'),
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
    d = pd.read_excel(raw("data_covid-19.xlsx"))
    assert len(d) == 273 and d["id"].is_unique
    d["id"] = range(1, 274)
    d["cov_gender"] = d["Gender"].str.lower()
    d["cov_age_group"] = d["Age"]
    d["cov_position"] = d["What is your academic position?"]
    scale = {"Not at all": 1, "Little": 2, "Much": 3}
    for table, stem, n in (("work_ability", "has impacted your ability in", 4), ("relationships", "has influenced your relationships", 9),
                           ("routines", "has changed your routines in", 7), ("work_satisfaction", "satisfaction with...", 8)):
        cols = [c for c in d.columns if stem in c]
        assert len(cols) == n, (stem, len(cols))
        items = {c: re.sub(r"[^a-z0-9]+", "_", c.split(" - ")[-1].strip().lower()).strip("_") for c in cols}
        x = d.copy()
        for c in cols:
            assert set(x[c].dropna()) <= set(scale)
            x[c] = x[c].map(scale)
        write("ozturkcan_2024_" + table, x, items, [1, 2, 3], ["cov_gender", "cov_age_group", "cov_position"])


if __name__ == "__main__":
    main()
