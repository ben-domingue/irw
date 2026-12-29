#!/usr/bin/env python3
# Source: https://zenodo.org/records/19683959
# DOI: 10.5281/zenodo.19683959
# Porreca, A., & Monaro, M. (2026). Risk for child abuse, executive functioning, psychological distress, and work-related stress in parents - Dataset [Data set]. Zenodo. https://doi.org/10.5281/zenodo.19683959
# Data: ChAbuse_EF_PsyDistress_and_Work-stress_in_parents_Dataset.xlsx
# License: CC BY 4.0 (stated on the deposit)
# Codebook: none
# Italian parents, 140 people. BRIEF-A, 75 items, 1-3; DASS-21, 21 items, 0-3.
# Left out: the 34 BCAPI items, because the deposit does not say whether they are raw or scored answers; POS and PAFAS items, too few or not identified.
# Questions on abuse and on psychological problems are not carried over.
# Item text: DASS-21 shipped, the official English form (public domain) by item number; the Italian form given is not in the deposit. BRIEF-A not shipped --
# item numbers only, and a commercial test.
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
CACHE = os.path.join(ROOT, "automated_finding", "runs", "raw_cache", "porreca_2026_parents_battery")
FILES = {
    'ChAbuse_EF_PsyDistress_and_Work-stress_in_parents_Dataset.xlsx': ('https://zenodo.org/api/records/19683959/files/ChAbuse,%20EF,%20PsyDistress%20and%20Work-stress%20in%20parents_Dataset.xlsx/content',
        'aeb323618cdd83dd9e83283d6060b006436c8779416caa871c96fd471268f919'),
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
    d = pd.read_excel(raw("ChAbuse_EF_PsyDistress_and_Work-stress_in_parents_Dataset.xlsx"))
    assert len(d) == 140
    d["id"] = range(1, 141)
    d["cov_age"] = d["Età"]
    write("porreca_2026_brief_a", d, [f"BRIEF-A_{i}" for i in range(1, 76)], [1, 2, 3], ["cov_age"])
    write("porreca_2026_dass21", d, [f"DASS_{i}" for i in range(1, 22)], [0, 1, 2, 3], ["cov_age"])


if __name__ == "__main__":
    main()
