#!/usr/bin/env python3
# Source: https://zenodo.org/records/22006953
# DOI: 10.5281/zenodo.22006953
# Ni, Q. (2026). Dataset for "What Shapes Continuance Intention in 3D Otome Games? Roles of 3D Embodied Aesthetics, Personalized Emotional Companionship, and Homogenized Feedback" [Data set]. Zenodo. https://doi.org/10.5281/zenodo.22006953
# Data: 01_anonymized_survey_data.csv
# License: CC BY 4.0 (stated on the deposit)
# Codebook: https://zenodo.org/api/records/22006953/files/02_survey_variable_codebook.xlsx/content
# 320 players. Coding from the deposit's codebook, 1-7 Likert, no item reverse-coded.
# Item text: enablers and inhibitors shipped (codebook, English; the survey was in Chinese). The other four scales have a placeholder instead of wording in the codebook.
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
CACHE = os.path.join(ROOT, "automated_finding", "runs", "raw_cache", "ni_2026_otome")
FILES = {
    '01_anonymized_survey_data.csv': ('https://zenodo.org/api/records/22006953/files/01_anonymized_survey_data.csv/content',
        '5dc8f7e939d142edcbec07661645743bddbb3122b0868ba59abee896a306ff48'),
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
    d = pd.read_csv(raw('01_anonymized_survey_data.csv'), encoding='utf-8-sig')
    assert len(d) == 320
    d["id"] = range(1, 321)
    d["cov_age"] = d["AGE"]
    scales = {
        'enablers': [f"E{i}" for i in range(1, 23)],
        'inhibitors': [f"I{i}" for i in range(1, 12)],
        'continuance': [f"CI{i}" for i in range(1, 4)],
        'immersive_tendency': [f"IMM{i}" for i in range(1, 5)],
        'attachment_anxiety': [f"A{i}" for i in range(1, 4)],
        'attachment_avoidance': [f"AD{i}" for i in range(1, 4)],
    }
    every = [c for v in scales.values() for c in v]
    d["cov_repeated_row"] = repeated(d, every)
    covs = ['cov_age', 'cov_repeated_row']
    for name, items in scales.items():
        write("ni_2026_otome_" + name, d, items, list(range(1, 8)), covs)


if __name__ == "__main__":
    main()
