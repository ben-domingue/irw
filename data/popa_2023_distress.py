#!/usr/bin/env python3
# Source: https://zenodo.org/records/7923624
# DOI: 10.5281/zenodo.7923624
# Popa, A.-B., & Maftei, A. (2023). Dataset_Predictors Of Adults' Psychological Distress [Data set]. Zenodo.
# Data: Dataset_Sleep and Distress.sav
# License: CC BY 4.0 (Zenodo record)
# Codebook: none
# Romanian adults, 236 people.
#   rejection       TERS1-18, rejection items, 1-5 (the file's score is REJECTION_total)
#   smartphone_use  SASSV1-10, Smartphone Addiction Scale - Short Version, 1-6
#   dass21          DASS1-21, 0-3 (DASSS7 in the file is a typing error for DASS7)
# Left out: the sleep scale (SQS1-28), which was reverse-coded before deposit without saying which items.
# Item text: not shipped -- no item wording in the file.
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
CACHE = os.path.join(ROOT, "automated_finding", "runs", "raw_cache", "popa_2023_distress")
FILES = {
    "sleep_and_distress.sav": ("https://zenodo.org/api/records/7923624/files/Dataset_Sleep%20and%20Distress.sav/content",
        "21f934a789157760f708150a603843fbc5e5cc10edea0071741acbde528eebff"),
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
    d, _ = pyreadstat.read_sav(raw("sleep_and_distress.sav"))
    assert len(d) == 236, d.shape
    d = d.rename(columns={"DASSS7": "DASS7"})
    d["id"] = range(1, len(d) + 1)
    d["cov_age"] = d["Age"].astype("Int64")
    d["cov_gender"] = d["Gender"].map({1: "male", 2: "female"})
    covs = ["cov_age", "cov_gender"]
    ters, sas, dass = [f"TERS{i}" for i in range(1, 19)], [f"SASSV{i}" for i in range(1, 11)], [f"DASS{i}" for i in range(1, 22)]
    d["cov_repeated_row"] = repeated(d, ters + sas + dass)
    if d["cov_repeated_row"].any():
        print("repeated rows", int(d["cov_repeated_row"].sum()))
        covs.append("cov_repeated_row")
    write("popa_2023_rejection", d, ters, [1, 2, 3, 4, 5], covs)
    write("popa_2023_smartphone_use", d, sas, [1, 2, 3, 4, 5, 6], covs)
    write("popa_2023_dass21", d, dass, [0, 1, 2, 3], covs)


if __name__ == "__main__":
    main()
