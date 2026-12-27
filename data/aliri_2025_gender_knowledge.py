#!/usr/bin/env python3
# Source: https://zenodo.org/records/15176492
# DOI: 10.5281/zenodo.15176492
# Aliri, J. (2025). Knowledge Scale development [Data set]. Zenodo. https://doi.org/10.5281/zenodo.15176492
# Data: Sexes_knowledge_manuscript.sav
# License: CC BY 4.0 (stated on the deposit)
# Codebook: none
# 1 = right, 0 = wrong or "do not know". The deposit scores wrong answers -0.33 and "do not know" 0; both are 0 here.
# Item text: not shipped -- the variable labels have the stems in Spanish, but the answer options are not in the deposit.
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
CACHE = os.path.join(ROOT, "automated_finding", "runs", "raw_cache", "aliri_2025_gender_knowledge")
FILES = {
    'Sexes_knowledge_manuscript.sav': ('https://zenodo.org/api/records/15176492/files/Sexes_knowledge_manuscript.sav/content',
        '5db838aabb43ec0b6e821dc9c68db055c2703c5ec3e9180e2af4d5d8fc459056'),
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
    d = pd.read_spss(raw('Sexes_knowledge_manuscript.sav'), convert_categoricals=False)
    for i in range(1, 11):
        s = d[f"Know_{i}_Corregido"]
        d[f"Know_{i}"] = (s == 1).astype(int).where(s.notna())
    assert len(d) == 591
    d["id"] = range(1, 592)
    d["cov_age"] = d["Age"]
    d["cov_study_year"] = d["Year"]
    d["cov_gender"] = d["Gender"].map({1.0: 'male', 2.0: 'female', 3.0: 'non-binary'})
    covs = ['cov_age', 'cov_study_year', 'cov_gender']
    write("aliri_2025_gender_knowledge", d, [f"Know_{i}" for i in range(1, 11)], list(range(0, 2)), covs)


if __name__ == "__main__":
    main()
