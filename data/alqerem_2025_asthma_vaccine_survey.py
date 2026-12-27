#!/usr/bin/env python3
# Source: https://zenodo.org/records/15189146
# DOI: 10.5281/zenodo.15189146
# Al-Qerem, W. (2025). Vaccination literacy [Data set]. Zenodo. https://doi.org/10.5281/zenodo.15189146
# Data: data.sav
# License: CC BY 4.0 (stated on the deposit)
# Codebook: variable and value labels of the data file
# 400 people with asthma, aged 4 to 85. Asthma control: 1 the problem was present in the last four weeks. EQ-5D: 1 no problems, 2 some, 3 extreme. The vaccine literacy items were answered by few people (31 and 164; 119 of the 164 gave one answer to all items) and are left out. These are the 400 people of zenodo 16206724 (data/alqerem_2025_vaccine_literacy.py): every time stamp agrees, in the same order, so id names the same person in the tables of both scripts.
# Item text: not shipped -- published scales (GINA symptom control, EQ-5D); the Arabic wording is in the variable labels
# PII: none in the file.
# id is the row position in the source file unless stated above; resp is as recorded unless stated above.

import hashlib
import os
import sys
import urllib.request

import pandas as pd
import pyreadstat

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from irw_validate._checks import run_qc  # noqa: E402

OUT = os.path.join(ROOT, "automated_finding", "irw_output")
CACHE = os.path.join(ROOT, "automated_finding", "runs", "raw_cache", "alqerem_2025_asthma_vaccine_survey")
FILES = {
    'data.sav': ('https://zenodo.org/api/records/15189146/files/vaccine.sav/content',
        '5c64e4ee781519637f34b475699df8702d0abe25980c9004e37b6b7fa0697669'),
}

def sav(path):
    x, m = pyreadstat.read_sav(path)
    return x, m.variable_value_labels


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
    d, lab = sav(raw("data.sav"))
    assert len(d) == 400
    d["id"] = range(1, 401)
    d["cov_age"] = d["Age"].astype("Int64")
    for c in ("sex", "education", "income", "marital", "children"):
        d["cov_" + c] = d[c].map(lab[c])
    d["cov_education"] = d["cov_education"].replace({"Elementry school": "Elementary school", "University / collage degree": "University / college degree"})
    covs = ["cov_age", "cov_sex", "cov_education", "cov_income", "cov_marital", "cov_children"]
    write("alqerem_2025_asthma_control_vax", d, ["C1", "C2", "C3", "C4"], [0, 1], covs)
    write("alqerem_2025_eq5d3l_asthma", d, ["q1", "q2", "q3", "q4", "q5"], [1, 2, 3], covs)


if __name__ == "__main__":
    main()
