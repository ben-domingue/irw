#!/usr/bin/env python3
# Source: https://doi.org/10.6084/m9.figshare.29430341.v1
# DOI: 10.6084/m9.figshare.29430341.v1
# Liu, A. (2025). Longitudinal cross-lagged relationships of depression, anxiety, and somatic symptoms among adolescents with bullying victimization experiences [Data set]. figshare. https://doi.org/10.6084/m9.figshare.29430341.v1
# Data: dataT1clean.xlsx, dataT2clean.xlsx, dataT3clean.xlsx
# License: CC BY 4.0 (CC BY 4.0 on the DataCite record)
# Codebook: none
# Adolescents who had been bullied, 549 people at three waves. Somatic symptoms from the Youth Self-Report, 11 items, 0-2.
# The files have no id column; rows are matched by position (somatic totals correlate 0.34 to 0.45 between waves).
# The anxiety (STAI) and depression (CES-D) items are left out: their positively worded items look reverse-scored, nothing in the deposit says so, and two CES-D items use the codes 0, 2, 3, 4 at wave 1.
# Item text: not shipped -- item numbers only; the Youth Self-Report is a commercial instrument.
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
CACHE = os.path.join(ROOT, "automated_finding", "runs", "raw_cache", "liu_2025_somatic_symptoms")
FILES = {
    'dataT1clean.xlsx': ('https://ndownloader.figshare.com/files/55740470',
        '1dacc652fcaf4157c0f63ce9bb4c1e5ac033b88b33a7089fb5759bb0dc17a881'),
    'dataT2clean.xlsx': ('https://ndownloader.figshare.com/files/55740473',
        '1f69fe870f347789d3eb5df486415ffbd2ad7627827dd553c0aed00d4769595b'),
    'dataT3clean.xlsx': ('https://ndownloader.figshare.com/files/55740476',
        '3fffe61d0a5b43d5309c123a9007ca152f186bc0400905303abe1b068181aa34'),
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
    for w in (1, 2, 3):
        x = pd.read_excel(raw(f"dataT{w}clean.xlsx"))
        assert len(x) == 549
        x["id"] = range(1, 550)
        x["wave"] = w
        parts.append(x)
    d = pd.concat(parts, ignore_index=True)
    write("liu_2025_somatic_symptoms", d, [c for c in d.columns if c.startswith("YSR")], [0, 1, 2], ["wave"])


if __name__ == "__main__":
    main()
