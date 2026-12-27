#!/usr/bin/env python3
# Source: https://doi.org/10.5061/dryad.h18931zvj
# DOI: 10.5061/dryad.h18931zvj
# Kumar Koodamara, N., Layek, D., Noronha, S., & Rao, R. (2024). Coded respondent survey data to analyze the impact of big five personality traits on student engagement consisting of their emotional and physical engagement [Data set]. Dryad. https://doi.org/10.5061/dryad.h18931zvj
# Data: Coded_datasheet.xlsx
# License: CC0 1.0 (stated on the deposit)
# Codebook: https://datadryad.org/api/v2/files/3433118/download
# 206 students. EE is emotional, PE physical and CE cognitive engagement.
# The personality items of the file are not built: some were reversed before deposit without saying which, and the item list files some under another trait.
# Item text: not shipped -- the scale of Burch et al. (2015) is a published one with no grant found; the wording is in the README.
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
CACHE = os.path.join(ROOT, "automated_finding", "runs", "raw_cache", "koodamara_2024_engagement")
FILES = {
    'Coded_datasheet.xlsx': ('https://datadryad.org/api/v2/files/3433113/download',
        'ff668c72f55c34890635393e2182d72034b273ab9e69b3eb686d59806667a2c2'),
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
    d = pd.read_excel(raw('Coded_datasheet.xlsx'))
    assert len(d) == 206
    d["id"] = range(1, 207)
    d["cov_gender"] = d["GEN"].map({1: "female", 2: "male", 3: "prefer not to say"})
    write("koodamara_2024_engagement", d, [f"{p}{i}" for p in ("EE", "PE", "CE") for i in range(1, 7)], [1, 2, 3, 4, 5], ["cov_gender"])


if __name__ == "__main__":
    main()
