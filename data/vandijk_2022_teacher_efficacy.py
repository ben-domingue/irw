#!/usr/bin/env python3
# Source: https://doi.org/10.34894/KEIQRD
# DOI: 10.34894/KEIQRD
# van Dijk, E. (2022). Data for "Phases in novice university teachers’ development of self-efficacy across and within teacher tasks: A Rasch analysis" [Data set]. DataverseNL. https://doi.org/10.34894/KEIQRD
# Data: anonymous_data_se_nov_univ_teach.sav
# License: CC0 1.0 (CC0 1.0 on the DataverseNL record)
# Codebook: questionnaire_se_nov_univ_teach.pdf
# Novice university teachers in the Netherlands, 201 people. Confidence in 32 teaching tasks in five areas, 1 not confident to 5 completely confident.
# 99 is the missing code. Area means are left out.
# Item text: shipped (questionnaire PDF in the deposit, matched through the SPSS variable labels).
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
CACHE = os.path.join(ROOT, "automated_finding", "runs", "raw_cache", "vandijk_2022_teacher_efficacy")
FILES = {
    "anonymous_data_se_nov_univ_teach.sav": ("https://dataverse.nl/api/access/datafile/299577?format=original",
        "e84fc79c0ca84ab58b939474d3a216f15877a3f9dfbd9288c46c13f48c82ea33"),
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


def write(table, wide, items, allowed, covs, undo=(), top=None, floor=100):
    """Melt `items` ({source column: item code}) and write one IRW table.

    `undo` lists item codes the deposit had reverse-coded; they are returned to the answer given (top - x).
    """
    items = items if isinstance(items, dict) else {c: c for c in items}
    x = wide[list(items) + covs].rename(columns=items).copy()
    x.insert(0, "id", wide["id"])
    long = x.melt(id_vars=["id"] + covs, value_vars=list(dict.fromkeys(items.values())), var_name="item", value_name="resp")
    long["resp"] = pd.to_numeric(long["resp"], errors="coerce")
    long = long.dropna(subset=["resp"])
    bad = ~long["resp"].isin(allowed)
    if bad.any():
        print(table, "dropped", int(bad.sum()), "cells outside the scale:", sorted(long.loc[bad, "resp"].unique())[:8])
    long = long[~bad]
    long["resp"] = long["resp"].astype(int)
    if undo:
        assert set(undo) <= set(long["item"])
        long["resp"] = long["resp"].where(~long["item"].isin(undo), top - long["resp"])
    key = ["id", "item"] + (["wave"] if "wave" in covs else [])
    long = long[["id", "item", "resp"] + covs].sort_values(key)
    assert not long.duplicated(key).any()
    assert long["id"].nunique() >= floor and long["item"].nunique() == len(set(items.values()))
    fails = [c for c in run_qc(long, permitted_values=allowed) if c.status == "fail"]
    assert not fails, fails
    os.makedirs(OUT, exist_ok=True)
    long.to_csv(os.path.join(OUT, table + ".csv"), index=False)
    print(f"{table}: {long['id'].nunique()} ids, {long['item'].nunique()} items, {len(long)} rows")


def main():
    d = pd.read_spss(raw("anonymous_data_se_nov_univ_teach.sav"), convert_categoricals=False)
    assert len(d) == 201
    d["id"] = range(1, 202)
    items = [c for c in d.columns if c.endswith("_SE") and c[0] == "T"]
    assert len(items) == 32
    write("vandijk_2022_teacher_efficacy", d, items, [1, 2, 3, 4, 5], [])


if __name__ == "__main__":
    main()
