#!/usr/bin/env python3
# Source: https://journals.plos.org/plosone/article?id=10.1371/journal.pone.0227858
# DOI: 10.1371/journal.pone.0227858
# Tefera, G. M., Megersa, W. A., & Gadisa, D. A. (2020). Health-related quality of life and its determinants among ambulatory patients with epilepsy at Ambo General Hospital, Ethiopia: Using WHOQOL-BREF. PLOS ONE, 15(1), e0227858. https://doi.org/10.1371/journal.pone.0227858
# Data: pone.0227858.s001.sav
# License: CC BY 4.0 (stated on the deposit)
# Codebook: https://ndownloader.figshare.com/files/21216996
# Outpatients with epilepsy at Ambo General Hospital, Ethiopia, 121 people. WHOQOL-BREF, 26 items, 1-5, given in Afaan Oromo.
# Codes are as labelled in the file; items 3, 4 and 26 are labelled 1 for the worst answer, so 5 is the better answer on every item.
# One value of 42 is dropped. The 12th column is spelled quesion12 in the source and is kept that way.
# Diagnosis details and other free text are left out.
# Item text: not shipped -- the WHOQOL terms bar reproduction.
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
CACHE = os.path.join(ROOT, "automated_finding", "runs", "raw_cache", "tefera_2020_whoqol_bref")
FILES = {
    'pone.0227858.s001.sav': ('https://ndownloader.figshare.com/files/21216993',
        '734260c6c542bb353809e2f529968ea0eb8e27ffe166afd9df6afb94dff0daef'),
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
    d = pd.read_spss(raw("pone.0227858.s001.sav"), convert_categoricals=False)
    assert len(d) == 121
    d["id"] = range(1, 122)
    d["cov_gender"] = d["sex"].map({0: "male", 1: "female"})
    d["cov_age"] = d["age"]
    d["cov_education"] = d["levelofeducation"]
    items = [f"question{i}" if i != 12 else "quesion12" for i in range(1, 27)]
    write("tefera_2020_whoqol_bref", d, items, [1, 2, 3, 4, 5], ["cov_gender", "cov_age", "cov_education"])


if __name__ == "__main__":
    main()
