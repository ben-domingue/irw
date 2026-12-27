#!/usr/bin/env python3
# Source: https://zenodo.org/records/19646193
# DOI: 10.5281/zenodo.19646193
# Duplaga, M. (2026). Digital Predictors of Susceptibility to Health Misinformation After Adjusting for Sociopolitical Factors and Health Literacy [Data set]. Zenodo. https://doi.org/10.5281/zenodo.19646193
# Data: data.xlsx
# License: CC BY 4.0 (stated on the deposit)
# Codebook: sheet Variables of the data file
# 2,701 internet users in Poland. The panel number of the respondent is not carried over. HLS-EU: 0 is hard to say or not applicable and is missing. The two questions placed before the eHEALS items (EHEALS_1 on usefulness, EHEALS_2 on importance) have other answer words and are left out. Statements on health in the susceptibility scale run from 1 decidedly untrue to 6 decidedly true.
# Item text: not shipped -- the file names the items by position only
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
CACHE = os.path.join(ROOT, "automated_finding", "runs", "raw_cache", "duplaga_2026_misinformation")
FILES = {
    'data.xlsx': ('https://zenodo.org/api/records/19646193/files/Dataset.xlsx/content',
        'a83a639e1a41eeec4a4ef2a6b48d95793a1a1d915c6f9c484beef8c5e99db948'),
}


def raw(name):
    """Download once, check the sha256, return the local path."""
    url, sha = FILES[name]
    os.makedirs(CACHE, exist_ok=True)
    path = os.path.join(CACHE, name)
    if not os.path.exists(path):
        req = urllib.request.Request(url, headers={"User-Agent": "irw-pipeline/1.0"})
        with urllib.request.urlopen(req, timeout=1200) as r:
            body = r.read()
        assert hashlib.sha256(body).hexdigest() == sha, name + " changed at the source"
        with open(path, "wb") as fh:
            fh.write(body)
    with open(path, "rb") as fh:
        assert hashlib.sha256(fh.read()).hexdigest() == sha, name + " changed at the source"
    return path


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
    d = pd.read_excel(raw("data.xlsx"))
    assert len(d) == 2701 and d["ID"].is_unique
    d["id"] = range(1, 2702)
    d["cov_age"] = d["AGE"]
    d["cov_gender"] = d["GENDER"].map({0: "female", 1: "male"})
    d["cov_residence"] = d["RESID"].map({0: "rural", 1: "urban <20,000", 2: "urban 20,000-100,000", 3: "urban 100,000-200,000", 4: "urban 200,000-500,000", 5: "urban >500,000"})
    d["cov_education"] = d["EDUC"].map({0: "lower than secondary", 1: "secondary", 2: "post-secondary non-university", 3: "bachelor", 4: "master"})
    covs = ["cov_age", "cov_gender", "cov_residence", "cov_education"]
    five = [1, 2, 3, 4, 5]
    for name, stem, a, b, ok in (("bsmas", "BSMAS", 1, 6, five), ("cius5", "CIUS", 1, 5, five), ("eheals", "EHEALS", 3, 10, five), ("hls_eu_q16", "HL", 1, 16, [1, 2, 3, 4]), ("health_misinfo", "SHM", 1, 12, [1, 2, 3, 4, 5, 6])):
        if stem == "HL":
            d[[f"HL_{i}" for i in range(1, 17)]] = d[[f"HL_{i}" for i in range(1, 17)]].replace(0, pd.NA)
        write("duplaga_2026_users_" + name, d, [f"{stem}_{i}" for i in range(a, b + 1)], ok, covs)


if __name__ == "__main__":
    main()
