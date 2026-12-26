#!/usr/bin/env python3
# Source: https://zenodo.org/records/8143912
# DOI: 10.5281/zenodo.8143912
# Nielsen, T. (2023). Data for analyses by graphical loglinear Rasch models of the PSFP and the PLCFP subscales of the PSSFP [Data set]. Zenodo. https://doi.org/10.5281/zenodo.8143912
# Data: PSSFP_data.csv
# License: CC BY 4.0 (stated on the deposit)
# Codebook: none
# Danish student teachers, 359 people. PSSFP, stress in field practice, 10 items, 0 never to 4 very often.
# Items 4, 5, 7 and 8 are deposited reversed (record description; columns end in r); they are turned back to the answer given, 4 - x.
# The campus letter is left out.
# Item text: not shipped -- item numbers only; needs the published PSSFP.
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
CACHE = os.path.join(ROOT, "automated_finding", "runs", "raw_cache", "nielsen_2023_pssfp")
FILES = {
    'PSSFP_data.csv': ('https://zenodo.org/api/records/8143912/files/PSSFP_data.csv/content',
        'b7704a0a270f5dd6f01a7ec0d8b85f009c2d5ec8c32231b7962e8daa3d6b297c'),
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
    d = pd.read_csv(raw("PSSFP_data.csv"), sep=";")
    assert len(d) == 359
    d["id"] = range(1, 360)
    d["cov_gender"] = d["gender"].map({1: "female", 2: "male"})
    d["cov_age_group"] = d["age"].map({1: "25 or younger", 2: "26 or older"})
    d["cov_practice_level"] = d["P_level"]
    d["cov_program"] = d["T_program"].map({1: "regular", 2: "other"})
    items = {c: c.rstrip("r") for c in d.columns if c[0] == "i" and c[1].isdigit()}
    write("nielsen_2023_pssfp", d, items, [0, 1, 2, 3, 4],
          ["cov_gender", "cov_age_group", "cov_practice_level", "cov_program"], undo=["i4", "i5", "i7", "i8"], top=4)


if __name__ == "__main__":
    main()
