#!/usr/bin/env python3
# Source: https://zenodo.org/records/25189773
# DOI: 10.5281/zenodo.25189773
# Yao, Z., & Jiang, X. (2026). Replication package for: Anticipated Response Profiles to a Concept Demonstration of an Intelligent Interactive Museum Exhibit: A Latent Profile Analysis with Embedded Qualitative Evidence of Content Salience [Data set]. Zenodo. https://doi.org/10.5281/zenodo.25189773
# Data: Supplementary_S2_Data_Workbook.xlsx
# License: CC BY 4.0 (stated on the deposit)
# Codebook: https://zenodo.org/api/records/25189773/files/Supplementary_S2_Data_Workbook.xlsx/content
# 597 university students, 27 items on a concept demonstration of an exhibit.
# 1 strongly disagree to 7 strongly agree (S3 questionnaire).
# SQ3 and SAT4 are stored as 8 minus the answer (variable dictionary) and are returned to the answer given.
# The open answers and the coding of them are not used.
# Item text: shipped (S3 questionnaire, English; the survey was in Chinese).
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
CACHE = os.path.join(ROOT, "automated_finding", "runs", "raw_cache", "yao_2026_exhibit")
FILES = {
    'Supplementary_S2_Data_Workbook.xlsx': ('https://zenodo.org/api/records/25189773/files/Supplementary_S2_Data_Workbook.xlsx/content',
        'a54a5f6c6aeb16cfa0ee564c991e76ed1e4e9213e3c6db18cfc0cca4e1690d06'),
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
    d = pd.read_excel(raw('Supplementary_S2_Data_Workbook.xlsx'), sheet_name='Data')
    assert len(d) == 597
    d["id"] = range(1, 598)
    d["cov_gender"] = d["gender"].map({1: "male", 2: "female"})
    d["cov_age"] = d["age_band"].map({1: "18-20", 2: "21-23", 3: "24-26", 4: "27 or above"})
    scales = {
        'interface_quality': [f"SQ{i}" for i in range(1, 5)],
        'content_quality': [f"IQ{i}" for i in range(1, 5)],
        'interactivity': [f"INT{i}" for i in range(1, 5)],
        'immersion': [f"IMM{i}" for i in range(1, 5)],
        'satisfaction': [f"SAT{i}" for i in range(1, 5)],
        'cultural_learning': [f"PCL{i}" for i in range(1, 5)],
        'intention': [f"BI{i}" for i in range(1, 4)],
    }
    every = [c for v in scales.values() for c in v]
    d["cov_repeated_row"] = repeated(d, every)
    covs = ['cov_gender', 'cov_age', 'cov_repeated_row']
    undo = {'interface_quality': ['SQ3'], 'satisfaction': ['SAT4']}  # stored as 8 minus the answer
    for name, items in scales.items():
        write("yao_2026_exhibit_" + name, d, items, list(range(1, 8)), covs, undo=undo.get(name, ()), top=8)


if __name__ == "__main__":
    main()
