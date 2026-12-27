#!/usr/bin/env python3
# Source: https://zenodo.org/records/3866196
# DOI: 10.5281/zenodo.3866196
# de Haas, M., & Onencan, A. M. (2020). Artificial Intelligence (AI), in the Breast Cancer Screening Programme Questionnaire and Data [Data set]. Zenodo. https://doi.org/10.5281/zenodo.3866196
# Data: Revised_Map_Bachelor_Thesis_Survey_May_30_2020_07.02.xlsx
# License: CC BY 4.0 (stated on the deposit)
# Codebook: none
# 250 answers after the two heading rows; some people stopped early. The three blocks describe three situations: two radiologists, a radiologist with AI, and AI alone.
# The response number, dates and the free-text answer are not used.
# Item text: not shipped -- the headings hold the full wording; the items are adapted from a published trust-in-technology scale and no grant was found.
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
CACHE = os.path.join(ROOT, "automated_finding", "runs", "raw_cache", "dehaas_2020_screening")
FILES = {
    'Revised_Map_Bachelor_Thesis_Survey_May_30_2020_07.02.xlsx': ('https://zenodo.org/api/records/3866196/files/Revised_Map%20Bachelor%20Thesis%20Survey_May%2030,%202020_07.02.xlsx/content',
        '4e3cae9faffb4237254f5f32c9184354833f39fe9319928369072b98e41d0101'),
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
    d = pd.read_excel(raw('Revised_Map_Bachelor_Thesis_Survey_May_30_2020_07.02.xlsx')).iloc[2:].reset_index(drop=True)
    assert len(d) == 250
    d["id"] = range(1, 251)
    scales = {
        'trust_doctors': [f"S1_{i}" for i in range(1, 14)],
        'trust_technology': [f"S2_{i}" for i in range(1, 14)],
        'trust_ai': [f"S3_{i}" for i in range(1, 14)],
    }
    every = [c for v in scales.values() for c in v]
    covs = []
    for name, items in scales.items():
        write("dehaas_2020_screening_" + name, d, items, list(range(1, 6)), covs)


if __name__ == "__main__":
    main()
