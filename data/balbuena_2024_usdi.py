#!/usr/bin/env python3
# Source: https://doi.org/10.6084/m9.figshare.25187978
# DOI: 10.6084/m9.figshare.25187978
# Balbuena, S. (2024). Stat 173 Data for Rasch Modelling [Data set]. figshare. https://doi.org/10.6084/m9.figshare.25187978
# Data: STAT173.xlsx
# License: CC BY 4.0 (stated on the deposit)
# Codebook: none
# Filipino students, 441 people. University Student Depression Inventory (USDI), 30 items, 1-5.
# Item prefixes: LG lethargy, CE cognitive-emotional, AM academic motivation. Four rows of summary statistics under the data are not read.
# The frequency-weight column is left out.
# Item text: not shipped -- item codes only; needs the published USDI.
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
CACHE = os.path.join(ROOT, "automated_finding", "runs", "raw_cache", "balbuena_2024_usdi")
FILES = {
    'STAT173.xlsx': ('https://ndownloader.figshare.com/files/44467112',
        'e93d3492af8f94e514495ba5f0434ea1bfb88e2d0f0fa920505fe5484b14f3a6'),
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
    d = pd.read_excel(raw("STAT173.xlsx"))
    d = d[d["ID"].notna()].copy()
    assert len(d) == 441 and d["ID"].is_unique
    d["id"] = d["ID"].astype(int)
    d["cov_gender"] = d["SEX"].str.lower()
    d["cov_age"] = d["AGE"]
    items = [c for c in d.columns if c[:2] in ("LG", "CE", "AM") and c[2:].isdigit()]
    assert len(items) == 30
    write("balbuena_2024_usdi", d, items, [1, 2, 3, 4, 5], ["cov_gender", "cov_age"])


if __name__ == "__main__":
    main()
