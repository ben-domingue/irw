#!/usr/bin/env python3
# Source: https://doi.org/10.25403/upresearchdata.24454258.v1
# DOI: 10.25403/upresearchdata.24454258.v1
# Pruis, N. (2023). Evaluating the moderating and mediating effect of psychological ownership on the relationship between innovative work behaviour and person-environment fit within the South African context [Data set]. University of Pretoria. https://doi.org/10.25403/upresearchdata.24454258.v1
# Data: 16010079_Pruis_Nicole_Final_Results.xlsx
# License: CC BY 4.0 (stated on the deposit)
# Codebook: none
# 492 employees in the public and private sectors of South Africa. Innovative work behaviour (IWB1-9, 1-7), person-environment fit (FIT1-9, 1-5),
# job crafting (JC1-21, 1-5), psychological ownership (PO1-6, 1-7). The names come from the deposit's title and the column stems.
# A further block, SCS1-24, is not named in the deposit and is left out. Demographic codes are not explained; only age in years is kept.
# Item text: not shipped -- item codes only.
# PII: none in the file.
# id is the row position in the source file unless stated above; resp is as recorded unless stated above.

import hashlib
import os
import sys
import urllib.request

import pandas as pd
import re

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from irw_validate._checks import run_qc  # noqa: E402

OUT = os.path.join(ROOT, "automated_finding", "irw_output")
CACHE = os.path.join(ROOT, "automated_finding", "runs", "raw_cache", "pruis_2023_work_battery")
FILES = {
    '16010079_Pruis_Nicole_Final_Results.xlsx': ('https://ndownloader.figshare.com/files/42936778',
        '8da77187b6a62a1c60eeca860940f10dc0639b006fdbb58647872f90a8ab08a4'),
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
    d = pd.read_excel(raw('16010079_Pruis_Nicole_Final_Results.xlsx'))
    assert len(d) == 492
    d["id"] = range(1, 493)
    d["cov_age"] = d["DQ1"]
    for name, stem, n, top in [("innovative_work_behavior", "IWB", 9, 7), ("person_environment_fit", "FIT", 9, 5), ("job_crafting", "JC", 21, 5),
                               ("psychological_ownership", "PO", 6, 7)]:
        cols = [c for c in d.columns if re.fullmatch(stem + r"\d+", c)]
        assert len(cols) == n, (stem, cols)
        write(f"pruis_2023_{name}", d, cols, list(range(1, top + 1)), ["cov_age"])


if __name__ == "__main__":
    main()
