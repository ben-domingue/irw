#!/usr/bin/env python3
# Source: https://doi.org/10.17035/cardiff.35409322.v1
# DOI: 10.17035/cardiff.35409322.v1
# Lynham, A., Jones, I., & Walters, J. T. R. (2026). Web-Based Cognitive Testing in Psychiatric Research: Validation and Usability Study [Data set]. Cardiff University. https://doi.org/10.17035/cardiff.35409322.v1
# Data: compass-online_cognition_dataset.csv
# License: CC BY 4.0 (stated on the deposit)
# Codebook: https://ndownloader.figshare.com/files/72787078
# Volunteers in UK psychiatric genetics studies, with and without a psychiatric diagnosis, 1,132 with item answers of 1,227 in the file.
# WHODAS 2.0, 12 items, 0-4. The total is left out. The cognitive tests are deposited as scores, not trials, and are left out.
# Many respondents report no difficulty on any item, so identical rows are common and are not flagged.
# Item text: not shipped -- the column names are keywords, not the wording; needs the published WHODAS 2.0.
# PII: none; the depositors grouped age and diagnosis to protect participants.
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
CACHE = os.path.join(ROOT, "automated_finding", "runs", "raw_cache", "lynham_2026_whodas")
FILES = {
    'compass-online_cognition_dataset.csv': ('https://ndownloader.figshare.com/files/72787075',
        '071eccc475739cda3c5cc25080d2bbdccd8a4b3f3b6df5e98d13dc510846db0e'),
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
    d = pd.read_csv(raw("compass-online_cognition_dataset.csv"))
    assert len(d) == 1227 and d["Row_Number"].is_unique
    d["id"] = d["Row_Number"]
    d["cov_gender"] = d["Gender"].map({0: "female", 1: "male"})
    d["cov_age_group"] = d["Age_Group"]
    d["cov_diagnostic_group"] = d["Diagnostic_Group"]
    items = [c for c in d.columns if c.startswith("WHODAS_") and c != "WHODAS_Total"]
    assert len(items) == 12
    write("lynham_2026_whodas", d, items, [0, 1, 2, 3, 4], ["cov_gender", "cov_age_group", "cov_diagnostic_group"])


if __name__ == "__main__":
    main()
