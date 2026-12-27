#!/usr/bin/env python3
# Source: https://doi.org/10.5061/dryad.qd2nj
# DOI: 10.5061/dryad.qd2nj
# Bengtsson, S., & Datta Gupta, N. (2018). Data from: Identifying the effects of education on the ability to cope with a disability among individuals with disabilities [Data set]. Dryad. https://doi.org/10.5061/dryad.qd2nj
# Data: data.dta
# License: CC0 1.0 (stated on the deposit)
# Codebook: variable and value labels of the file
# Survey of Health, Impairment and Living Conditions in Denmark 2012, 18,957 people aged 16 to 64. Refusals and do not know (8 and 9) are missing. Questions asked only after a certain answer are left out, except the internet, casework and three discrimination items, which went to everyone concerned. Yes is 1 and no is 0. The savings choices are not used because each depended on the one before.
# Item text: not shipped -- the variable labels are English and cut off at 80 characters; the full Danish wording is in the SHILD 2012 questionnaire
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
CACHE = os.path.join(ROOT, "automated_finding", "runs", "raw_cache", "bengtsson_2018_shild")
FILES = {
    'data.dta': ('https://zenodo.org/api/records/4978419/files/SHILD2012_cens_eng_16-64.dta/content',
        'e9e720f14c9dd0cd3f7489cf3a80c62e7d5de77d86869d638bcf3ac82f74242f'),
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
    d = pd.read_stata(raw("data.dta"), convert_categoricals=False)
    assert len(d) == 18957
    d["id"] = range(1, 18958)
    d["cov_age"] = d["age"]
    d["cov_gender"] = d["gender"].map({1: "male", 2: "female"})
    d["cov_education"] = d["education"].map({0: "compulsory school", 1: "secondary school or more"})
    d["cov_job"] = d["job"].map({0: "no", 1: "yes"})
    covs = ["cov_age", "cov_gender", "cov_education", "cov_job"]
    t = "bengtsson_2018_shild_"
    write(t + "functioning", d, [f"B{i}" for i in range(1, 14)], [1, 2, 3, 4], covs)
    write(t + "personality", d, [f"D{i}" for i in range(1, 18)], [1, 2, 3, 4, 5], covs)
    write(t + "participation", d, [f"J{i}" for i in range(1, 16) if i != 5], list(range(1, 8)), covs)
    write(t + "internet_use", d, [f"K{i}" for i in range(1, 6)], list(range(1, 8)), covs)
    write(t + "casework", d, ["R3", "R4", "R5", "R6", "R9"], [1, 2, 3, 4], covs)
    for name, items in (("violence", ["N1", "N2", "N5", "N8", "N9", "N12", "N13"]), ("discrimination", ["Q1"] + [f"Q1_{x}" for x in "abcdefg"])):
        for c in items:
            d[c] = d[c].map({1: 1, 2: 0})
        write(t + name, d, items, [0, 1], covs)


if __name__ == "__main__":
    main()
