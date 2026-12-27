#!/usr/bin/env python3
# Source: https://zenodo.org/records/16993443
# DOI: 10.5281/zenodo.16993443
# Stonawski, M. (2025). Heterogeneity among Venezuelan migrants in terms of coping in the context of the population exodus from Venezuela. PLOS ONE, 20(9), e0332084. https://doi.org/10.1371/journal.pone.0332084
# Data: MICLACAS_PlosOne_Dataset_Version_1-0.dta
# License: CC BY 4.0 (stated on the deposit)
# Codebook: none
# The questions were answered on five steps, never to always; the file has them in two groups, 0 and 1. The letters give the subscale and the number the place in the questionnaire.
# Item text: not shipped -- a published questionnaire; the variable labels give the item number only.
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
CACHE = os.path.join(ROOT, "automated_finding", "runs", "raw_cache", "stonawski_2025_csi")
FILES = {
    'MICLACAS_PlosOne_Dataset_Version_1-0.dta': ('https://zenodo.org/api/records/16993443/files/MICLACAS_PlosOne%20Dataset_Version%201-0.dta/content',
        '98621766d2d0be5c000807f46aa90423f93f77b5be4da42e4cc5f5aabe10f184'),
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
    d = pd.read_stata(raw('MICLACAS_PlosOne_Dataset_Version_1-0.dta'), convert_categoricals=False)
    assert len(d) == 305
    d["id"] = range(1, 306)
    d["cov_age_group"] = d["age_gr"]
    d["cov_sex_code"] = d["sex"]
    d["cov_education"] = d["education"]
    covs = ['cov_age_group', 'cov_sex_code', 'cov_education']
    write("stonawski_2025_csi", d, [c for c in d.columns if c.startswith(("PrFE_", "EmFE_", "PrFD_", "EmFD_"))], list(range(0, 2)), covs)


if __name__ == "__main__":
    main()
