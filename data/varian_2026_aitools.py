#!/usr/bin/env python3
# Source: https://zenodo.org/records/21004222
# DOI: 10.5281/zenodo.21004222
# Varian, J., Caroline, M., & Sunardi, J. F. (2026). What Factors Determine the Continuance Intention for using AI tools in Self-Directed Learning? [Data set]. Zenodo. https://doi.org/10.5281/zenodo.21004222
# Data: Raw_Data_after_cleaning_.xlsx
# License: CC BY 4.0 (stated on the deposit)
# Codebook: https://zenodo.org/api/records/21004222/files/Questionnaire%20List.docx/content
# 235 students, 38 items in ten scales named in Questionnaire List.docx.
# Item text: not shipped -- the scales are adapted from published ones with no grant found; the wording is in Questionnaire List.docx, in Indonesian, code by code.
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
CACHE = os.path.join(ROOT, "automated_finding", "runs", "raw_cache", "varian_2026_aitools")
FILES = {
    'Raw_Data_after_cleaning_.xlsx': ('https://zenodo.org/api/records/21004222/files/Raw%20Data%20(after%20cleaning).xlsx/content',
        'b3901a57c9d0dedb0c97746577c3506143960e57bbf164c3207af27455155db0'),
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
    d = pd.read_excel(raw('Raw_Data_after_cleaning_.xlsx'))
    assert len(d) == 235
    d["id"] = range(1, 236)
    d["cov_gender"] = d["Jenis Kelamin (Gender)"].astype(str)
    scales = {
        'system': [f"SQ{i}" for i in range(1, 5)],
        'information': [f"IQ{i}" for i in range(1, 6)],
        'interaction': [f"SI{i}" for i in range(1, 5)],
        'autonomy': [f"PA{i}" for i in range(1, 5)],
        'competence': [f"PC{i}" for i in range(1, 4)],
        'motivation': [f"IM{i}" for i in range(1, 4)],
        'usefulness': [f"PU{i}" for i in range(1, 5)],
        'satisfaction': [f"SA{i}" for i in range(1, 5)],
        'continuance': [f"CI{i}" for i in range(1, 5)],
        'risk': [f"PR{i}" for i in range(1, 4)],
    }
    every = [c for v in scales.values() for c in v]
    covs = ['cov_gender']
    for name, items in scales.items():
        write("varian_2026_aitools_" + name, d, items, list(range(1, 6)), covs)


if __name__ == "__main__":
    main()
