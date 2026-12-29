#!/usr/bin/env python3
# Source: https://doi.org/10.5061/dryad.sf0fc75
# DOI: 10.5061/dryad.sf0fc75
# Morrison, M., Parton, K., Hine, D. W., & Hine, D. W. (2019). Data from: Increasing belief but issue fatigue: changes in Australian Household Climate Change Segments between 2011 and 2016 [Data set]. Dryad. https://doi.org/10.5061/dryad.sf0fc75
# Data: data.sav
# License: CC0 1.0 (stated on the deposit)
# Codebook: variable and value labels of the data file
# 4,205 people in Australia: 1,927 asked in 2011 and 2,278 in 2016 (cov_year; different people). Items keep the name of the column. Belief2 (kinds of cause) is nominal and not used. Inv14 is labelled -3 very bad to +3 very good but stored as 1 to 6 (no 0).
# Item text: not shipped -- the questionnaire follows the Six Americas survey of the Yale and George Mason programs, no grant; the variable and value labels have short wording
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
CACHE = os.path.join(ROOT, "automated_finding", "runs", "raw_cache", "morrison_2019_climate_survey")
FILES = {
    'data.sav': ('https://zenodo.org/api/records/4960768/files/Plos%20One%20data%202011%20and%202016%20Climate%20Change%20Survey%20060618.sav/content',
        'b334aabe2322bd77aefa1077eeed9963dfbdde772d1f1b88d290d79da443b829'),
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
    assert len(d) == 4205
    d["id"] = range(1, 4206)
    d["cov_year"] = d["Year2011"].map({0: 2016, 1: 2011}).astype("Int64")
    d["cov_age_group"] = d["Age_categories"].map(lab["Age_categories"])
    d["cov_male"] = d["Male"].astype("Int64")
    d["cov_education"] = d["Educ_categories"].replace({"": None})
    covs = ["cov_year", "cov_age_group", "cov_male", "cov_education"]
    for name, lead, numbers, allowed in (("beliefs", "Belief", [1] + list(range(3, 14)), range(0, 10)), ("involvement", "Inv", range(14, 23), range(1, 7)), ("behaviour", "Behaviour", range(23, 31), range(1, 11)), ("policy", "PSR", range(32, 37), range(1, 6))):
        items = [f"{lead}{i}" for i in numbers]
        for c in items:
            if lab.get(c):
                assert set(d[c].dropna()) <= set(lab[c]), c
        write("morrison_2019_climate_" + name, d, items, list(allowed), covs)


if __name__ == "__main__":
    main()
