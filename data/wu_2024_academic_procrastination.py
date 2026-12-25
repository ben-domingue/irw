#!/usr/bin/env python3
# Source: https://doi.org/10.6084/m9.figshare.26967178
# DOI: 10.6084/m9.figshare.26967178
# Data: Academic procrastination 1000 (2024).sav
# License: CC BY 4.0 (figshare's DataCite record for the DOI)
# Codebook: none; the .sav variable labels give the English wording
# Undergraduates in China, 969 people.
#   fear_of_failure      FOF1-25, Performance Failure Appraisal Inventory, 1-5
#   expectancy_value     EVB1-14, expectancy and task value for learning, 1-7
#   procrastination      AP1-25, Academic Procrastination Scale, 1-5
#   wellbeing            H1-24, wellbeing questionnaire, 1-5
#   perfectionism        P1-35, Frost Multidimensional Perfectionism Scale, 1-5
#   competitiveness      C1-15, personal development competitive attitude, 1-5
#   parental_authority   PS1-30, Parental Authority Questionnaire, mother form, 1-5
#   social_support       SS1-12, Multidimensional Scale of Perceived Social Support, 1-7
# P15 and P16 hold 66 answers of 6 on a five-point scale, with no explanation; they are dropped.
# Gender, education, parents' education and living area are deposited as numbers without a key, so they are not carried over.
# Item text: not shipped -- the labels hold the English wording of published third-party scales whose rights were not checked.
# PII: none in the file.
# id is the row position in the source file unless stated above; resp is as recorded unless stated above.

import hashlib
import os
import sys
import urllib.request

import pandas as pd
import pyreadstat

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from irw_validate._checks import run_qc  # noqa: E402

OUT = os.path.join(ROOT, "automated_finding", "irw_output")
CACHE = os.path.join(ROOT, "automated_finding", "runs", "raw_cache", "wu_2024_academic_procrastination")
FILES = {
    "academic_procrastination_2024.sav": ("https://ndownloader.figshare.com/files/49075045",
        "fed0f39c90f4ae612bc6a9f9836a8930c402c3b6989233e66be125e9e1a08a0b"),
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
    d, _ = pyreadstat.read_sav(raw("academic_procrastination_2024.sav"))
    assert len(d) == 969, d.shape
    d["id"] = range(1, len(d) + 1)
    d["cov_age"] = d["AGE"].astype("Int64")
    blocks = [("fear_of_failure", "FOF", 25, 5), ("expectancy_value", "EVB", 14, 7), ("procrastination", "AP", 25, 5),
              ("wellbeing", "H", 24, 5), ("perfectionism", "P", 35, 5), ("competitiveness", "C", 15, 5),
              ("parental_authority", "PS", 30, 5), ("social_support", "SS", 12, 7)]
    assert not repeated(d, [f"{p}{i}" for _, p, k, _ in blocks for i in range(1, k + 1)]).any()
    for table, p, k, top in blocks:
        write("wu_2024_" + table, d, [f"{p}{i}" for i in range(1, k + 1)], list(range(1, top + 1)), ["cov_age"])


if __name__ == "__main__":
    main()
