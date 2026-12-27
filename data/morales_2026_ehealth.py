#!/usr/bin/env python3
# Source: https://zenodo.org/records/24666306
# DOI: 10.5281/zenodo.24666306
# Morales, J., Huincho, M., Eguia, C. A., Siancas Cruces, T. E., Muñoz, N. Y., & Muñoz Vargas, C. C. (2026). Confirmatory Factor Analysis of the eHealth-Much [Data set]. Zenodo. https://doi.org/10.5281/zenodo.24666306
# Data: regdata.ehealth-much_29.11.2026.xlsx
# License: CC BY 4.0 (stated on the deposit)
# Codebook: none
# 1 = strongly disagree to 5 = strongly agree. Digital literacy is q1 to q7, digital self-management q8 to q12, digital skills q13 to q15, scientific empowerment q16 to q18. An earlier deposit of the group (table morales_2025_ehealth_much) has other people and 21 items. The region is not used.
# Item text: not shipped -- the deposit has the Spanish wording; the items follow the eHealth-Much instrument.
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
CACHE = os.path.join(ROOT, "automated_finding", "runs", "raw_cache", "morales_2026_ehealth")
FILES = {
    'regdata.ehealth-much_29.11.2026.xlsx': ('https://zenodo.org/api/records/24666306/files/regdata.ehealth-much%2029.11.2026.xlsx/content',
        'be5f5bb6aed3acbcb93a8a8a714641b0c285016997ff74cd33d66cd2c496594e'),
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
    d = pd.read_excel(raw('regdata.ehealth-much_29.11.2026.xlsx'), sheet_name="Data")
    assert len(d) == 366
    d["id"] = range(1, 367)
    d["cov_facility"] = d["p1"].map({1: 'health center', 2: 'hospital'})
    d["cov_age"] = d["p3"]
    d["cov_gender"] = d["p4"].map({1: 'female', 2: 'male'})
    d["cov_education"] = d["p5"].map({1: 'primary', 2: 'secondary', 3: 'technical', 4: 'university'})
    d["cov_marital_status"] = d["p6"].map({1: 'single', 2: 'cohabiting', 3: 'married', 4: 'separated', 5: 'widowed'})
    d["cov_internet_help"] = d["p9"].map({1: 'no help needed', 2: 'with help of a relative'})
    covs = ['cov_facility', 'cov_age', 'cov_gender', 'cov_education', 'cov_marital_status', 'cov_internet_help']
    write("morales_2026_ehealth", d, [f"q{i}" for i in range(1, 19)], list(range(1, 6)), covs)


if __name__ == "__main__":
    main()
