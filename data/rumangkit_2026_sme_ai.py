#!/usr/bin/env python3
# Source: https://zenodo.org/records/25174082
# DOI: 10.5281/zenodo.25174082
# Rumangkit, S. (2026). Dataset Questionnaire AI Adoption, Business Intelligence Capabilities, and SMEs Performance [Data set]. Zenodo. https://doi.org/10.5281/zenodo.25174082
# Data: Dataset_AI_Adoption_and_SMEs_Performance.xlsx
# License: CC BY 4.0 (stated on the deposit)
# Codebook: none
# 200 respondents. The description names these four constructs; AIC (six items) is not named and is left out.
# The deposit does not say which end of the scale is agreement.
# Item text: not shipped -- the deposit holds item codes only, no wording.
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
CACHE = os.path.join(ROOT, "automated_finding", "runs", "raw_cache", "rumangkit_2026_sme_ai")
FILES = {
    'Dataset_AI_Adoption_and_SMEs_Performance.xlsx': ('https://zenodo.org/api/records/25174082/files/Dataset_AI%20Adoption%20and%20SMEs%20Performance.xlsx/content',
        '17c135aedfd178e42e31b94cbd0fd22a83436e10d4345f9fc2c8fc852014f414'),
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
    d = pd.read_excel(raw('Dataset_AI_Adoption_and_SMEs_Performance.xlsx'))
    assert len(d) == 200
    d["id"] = range(1, 201)
    scales = {
        'ai_adoption': [f"AIA{i}" for i in range(1, 6)],
        'info_processing': [f"IPC{i}" for i in range(1, 6)],
        'bi_capability': [f"BIC{i}" for i in range(1, 6)],
        'performance': [f"SMEP{i}" for i in range(1, 7)],
    }
    every = [c for v in scales.values() for c in v]
    d["cov_repeated_row"] = repeated(d, every)
    covs = ['cov_repeated_row']
    for name, items in scales.items():
        write("rumangkit_2026_sme_ai_" + name, d, items, list(range(1, 6)), covs)


if __name__ == "__main__":
    main()
