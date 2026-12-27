#!/usr/bin/env python3
# Source: https://zenodo.org/records/24157188
# DOI: 10.5281/zenodo.24157188
# Walecki, P. (2026). De-identified Survey Dataset for the HMD Practical Tolerability Questionnaire [Data set]. Zenodo. https://doi.org/10.5281/zenodo.24157188
# Data: HMD__Practical_Tolerability_Questionnaire__deidentified_dataset.xlsx
# License: CC BY 4.0 (stated on the deposit)
# Codebook: none
# 118 medical students, after a 90-minute teaching session. The headings are the full questions; the item code is the section and the place of the question in it.
# Item text: shipped (the column headings hold the wording and the cells the answer labels; the questionnaire is the author's own).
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
CACHE = os.path.join(ROOT, "automated_finding", "runs", "raw_cache", "walecki_2026_hmd")
FILES = {
    'HMD__Practical_Tolerability_Questionnaire__deidentified_dataset.xlsx': ('https://zenodo.org/api/records/24157188/files/HMD_%20Practical%20Tolerability%20Questionnaire_%20deidentified_dataset.xlsx/content',
        '39ddc5a9b4ffd09799419d35b59ccef4e99b2e3b417b5959894e7e2ffd3a3439'),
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
    d = pd.read_excel(raw('HMD__Practical_Tolerability_Questionnaire__deidentified_dataset.xlsx'), sheet_name=0)
    code = {}
    for prefix, start, n in (("Visual and Eye", "visual_", 12), ("Physical and Somatic", "physical_", 22), ("Long-Term", "tolerability_", 51)):
        found = [c for c in d.columns if c.startswith(prefix)]
        assert len(found) == n
        code.update({c: f"{start}{i}" for i, c in enumerate(found, 1)})
    d = d.rename(columns=code)
    for c in code.values():
        d[c] = d[c].str.extract(r"^(\d) = ", expand=False).astype(float)
    assert len(d) == 118
    d["id"] = range(1, 119)
    d["cov_age"] = d["Age"].astype(str).replace("23", "23 or older")
    d["cov_gender"] = d["Gender"]
    d["cov_vr_experience"] = d["Have you previously used VR headsets?"]
    scales = {
        'visual': ([f"visual_{i}" for i in range(1, 13)], 0, 3),
        'physical': ([f"physical_{i}" for i in range(1, 23)], 0, 3),
        'tolerability': ([f"tolerability_{i}" for i in range(1, 52)], 1, 5),
    }
    d["cov_repeated_row"] = repeated(d, [c for v in scales.values() for c in v[0]])
    covs = ['cov_age', 'cov_gender', 'cov_vr_experience', 'cov_repeated_row']
    for name, (items, lo, hi) in scales.items():
        write("walecki_2026_hmd_" + name, d, items, list(range(lo, hi + 1)), covs)


if __name__ == "__main__":
    main()
