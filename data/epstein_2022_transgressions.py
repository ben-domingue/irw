#!/usr/bin/env python3
# Source: https://zenodo.org/records/5847375
# DOI: 10.5281/zenodo.5847375
# Epstein, R., & Zankich, V. R. (2022). The surprising power of a click requirement: How click requirements and warnings affect users’ willingness to disclose personal information. PLOS ONE, 17(2), e0263097. https://doi.org/10.1371/journal.pone.0263097
# Data: EPSTEIN___ZANKICH-POS-PC1-9-18-21-n1622-clean-anonymized.sav
# License: CC BY 4.0 (stated on the deposit)
# Codebook: none
# The answers yes and no are 1 and 0. "Maybe", "cannot remember" and an ended session are blank. The codes were checked against the counts of each answer in the file. cov_condition is the kind of warning shown. State, country and race are not used.
# Item text: not shipped -- the headings are short names only.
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
CACHE = os.path.join(ROOT, "automated_finding", "runs", "raw_cache", "epstein_2022_transgressions")
FILES = {
    'EPSTEIN___ZANKICH-POS-PC1-9-18-21-n1622-clean-anonymized.sav': ('https://zenodo.org/api/records/5847375/files/EPSTEIN_&_ZANKICH-POS-PC1-9-18-21-n1622-clean-anonymized.sav/content',
        '525d0292f08d494f70fd7165597d43ec535a6d78cabf36c343baa5c142d604cd'),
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
    d = pd.read_spss(raw('EPSTEIN___ZANKICH-POS-PC1-9-18-21-n1622-clean-anonymized.sav'), convert_categoricals=False)
    items = list(d.columns[d.columns.get_loc("droveReckless"):d.columns.get_loc("failedHelp") + 1])
    assert len(items) == 25
    assert ((d[items] == 1).sum(axis=1) == d["YES"]).all() and ((d[items] == 2).sum(axis=1) == d["NO"]).all()
    raw_answers = d[items].copy()
    d[items] = raw_answers.where(raw_answers.isin([1, 2])).replace({2: 0})
    assert len(d) == 1622
    d["id"] = range(1, 1623)
    d["cov_condition"] = d["condname"]
    d["cov_age"] = pd.to_numeric(d["age"], errors="coerce")
    d["cov_gender"] = d["gender"]
    d["cov_degree"] = d["degree"]
    covs = ['cov_condition', 'cov_age', 'cov_gender', 'cov_degree']
    write("epstein_2022_transgressions", d, items, list(range(0, 2)), covs)


if __name__ == "__main__":
    main()
