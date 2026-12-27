#!/usr/bin/env python3
# Source: https://zenodo.org/records/15850887
# DOI: 10.5281/zenodo.15850887
# Mojabi, O. (2025). Agile Development Impacts on Software Startup Companies - Questionnaire dataset [Data set]. Zenodo. https://doi.org/10.5281/zenodo.15850887
# Data: Questionnaire_Cleaned_.xlsx
# License: CC BY 4.0 (stated on the deposit)
# Codebook: none
# 121 people, questions 7 to 23, one or two per agile practice. The column headings give the question number and the practice; the item is q plus that number.
# Role and employment history are not used.
# The deposit does not say which end of the scale is agreement.
# Item text: not shipped -- the headings name the practice, not the question asked.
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
CACHE = os.path.join(ROOT, "automated_finding", "runs", "raw_cache", "mojabi_2025_agile")
FILES = {
    'Questionnaire_Cleaned_.xlsx': ('https://zenodo.org/api/records/15850887/files/Questionnaire%20(Cleaned).xlsx/content',
        '42819e37be50849386f40df8da98b7874b5fb1de5f5208eda49af26c9f2ac44c'),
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
    d = pd.read_excel(raw('Questionnaire_Cleaned_.xlsx'), sheet_name='Dataset')
    d = d.rename(columns={c: "q" + c.split("-")[0].strip() for c in d.columns[7:24]})
    assert len(d) == 121
    d["id"] = range(1, 122)
    d["cov_age"] = d["Age"].astype(str)
    scales = {
        'practices': ['q7', 'q8', 'q9', 'q10', 'q11', 'q12', 'q13', 'q14', 'q15', 'q16', 'q17', 'q18', 'q19', 'q20', 'q21', 'q22', 'q23'],
    }
    every = [c for v in scales.values() for c in v]
    covs = ['cov_age']
    for name, items in scales.items():
        write("mojabi_2025_agile_" + name, d, items, list(range(1, 8)), covs)


if __name__ == "__main__":
    main()
