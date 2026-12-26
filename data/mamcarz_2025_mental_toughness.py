#!/usr/bin/env python3
# Source: https://doi.org/10.6084/m9.figshare.30456308.v1
# DOI: 10.6084/m9.figshare.30456308.v1
# Mamcarz, P., & Rodrigues, N. (2025). Dataset Mental toughness [Data set]. figshare. https://doi.org/10.6084/m9.figshare.30456308.v1
# Data: Base_GPA_RM_SAT_DROPOUT_N_230.sav
# License: CC BY 4.0 (CC BY 4.0 on the DataCite record)
# Codebook: none
# Second-year university students in Portugal, 230 people. Mental Toughness Index, 8 items, 1-7 (columns RM1-8, labelled MT1-8); intention to drop out, 3 items, 1-5.
# One RM1 cell, 5.05, is a filled-in mean and is dropped. Parents' schooling and jobs are left out.
# Item text: not shipped -- the variable labels are the item codes, no value labels; needs the published scales.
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
CACHE = os.path.join(ROOT, "automated_finding", "runs", "raw_cache", "mamcarz_2025_mental_toughness")
FILES = {
    'Base_GPA_RM_SAT_DROPOUT_N_230.sav': ('https://ndownloader.figshare.com/files/59094950',
        '580b7b7b0541cdced68c3d6749ebb417ed977aa3104cf539e74b0ad45172401a'),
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
    d = pd.read_spss(raw("Base_GPA_RM_SAT_DROPOUT_N_230.sav"), convert_categoricals=False)
    assert len(d) == 230 and d["ID"].is_unique
    d["id"] = range(1, 231)
    d["cov_age"] = d["AGE"]
    write("mamcarz_2025_mental_toughness", d, [f"RM{i}" for i in range(1, 9)], [1, 2, 3, 4, 5, 6, 7], ["cov_age"])
    write("mamcarz_2025_dropout_intention", d, [f"DROP{i}" for i in range(1, 4)], [1, 2, 3, 4, 5], ["cov_age"])


if __name__ == "__main__":
    main()
