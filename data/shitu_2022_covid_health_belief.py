#!/usr/bin/env python3
# Source: https://doi.org/10.5061/dryad.dbrv15f2x
# DOI: 10.5061/dryad.dbrv15f2x
# Shitu, K., Adugna, A., Kassie, A., & Handebo, S. (2022). Application of health belief model for the assessment of COVID-19 preventive behavior and its determinants among students: A structural equation modeling analysis [Data set]. Dryad. https://doi.org/10.5061/dryad.dbrv15f2x
# Data: data.xls
# License: CC0 1.0 (stated on the deposit)
# Codebook: README of the deposit
# 370 secondary school students in Gondar, Ethiopia. Item names are those of the file. Questionnaire numbers (QID) repeat across schools, so id is the row; no two rows are the same.
# Item text: shipped for benefits, barriers, cues and behaviour (README); not for susceptibility, severity and self-efficacy, where the numbers of statements in the README and of columns in the file or their names differ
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
CACHE = os.path.join(ROOT, "automated_finding", "runs", "raw_cache", "shitu_2022_covid_health_belief")
FILES = {
    'data.xls': ('https://zenodo.org/api/records/6080809/files/COVID-19_preventive_behavior_among_students-HBM-PLS-SEM.xls/content',
        '28cc57612d5562c7bc2ec0b8e5820b0faba2aa4dbde0596777a8e5d0817d8256'),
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
    d = pd.read_excel(raw("data.xls"))
    assert len(d) == 370
    d["id"] = range(1, 371)
    q = lambda p, n: [f"{p}{i}" for i in range(1, n + 1)]
    for name, items in (("susceptibility", ["SUS_16"] + q("SUS", 5)), ("severity", q("SEV", 4)), ("benefits", q("BEN", 6)), ("barriers", q("BAR", 7)), ("self_efficacy", q("SEF", 4)), ("cues", q("CA", 3)), ("behavior", q("PHB", 8))):
        write("shitu_2022_covid_" + name, d, items, [1, 2, 3, 4, 5], [])


if __name__ == "__main__":
    main()
