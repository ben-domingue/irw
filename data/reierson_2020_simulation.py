#!/usr/bin/env python3
# Source: https://doi.org/10.23642/usn.12383978.v1
# DOI: 10.23642/usn.12383978.v1
# Reierson, I. Å., Sandvik, L., Solli, H., Haukedal, T. A., & Husebø, S. E. (2020). Psychometric testing of the Norwegian version of the Simulation Design Scale, the Educational Practices Questionnaire and the Student Satisfaction and Self-Confidence in Learning Scale in nursing education. International Journal of Nursing Studies Advances, 2, 100012. https://doi.org/10.1016/j.ijnsa.2020.100012
# Data: Psychometric_testing_simulation_evaluation_questionnaires.sav
# License: CC BY 4.0 (stated on the deposit)
# Codebook: none
# 105 Norwegian nursing students after simulation training, paper questionnaires. Norwegian versions of three scales, 1-5:
# Student Satisfaction and Self-Confidence in Learning (13), Educational Practices Questionnaire (16), Simulation Design Scale (20).
# The last two are answered twice, for agreement (EPQA, SDSA) and for importance (EPQB, SDSB), and make a table each.
# 0 has no value label and matches the file's count of "not relevant" answers for 100 of 105 people; those cells are left out.
# Item text: not shipped -- English wording is in the variable labels but the scales were given in Norwegian and belong to the National League for Nursing.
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
CACHE = os.path.join(ROOT, "automated_finding", "runs", "raw_cache", "reierson_2020_simulation")
FILES = {
    'Psychometric_testing_simulation_evaluation_questionnaires.sav': ('https://ndownloader.figshare.com/files/22819550',
        '7791dce6582815f9813f9fc9c67e11820efabec040cd6f4ddeae9db8ef0691fc'),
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
    import pyreadstat
    d, _ = pyreadstat.read_sav(raw('Psychometric_testing_simulation_evaluation_questionnaires.sav'))
    assert len(d) == 105
    d = d.copy()
    d["id"] = range(1, 106)
    d["cov_gender"] = d["Gender"].map({0: "female", 1: "male"})
    d["cov_age"] = d["Age"]
    d["cov_simulation_experience"] = d["Experience"].map({1: "no", 2: "yes"})
    for name, stem, n in [("sscl", "SSS", 13), ("epq_agreement", "EPQA", 16), ("epq_importance", "EPQB", 16), ("sds_agreement", "SDSA", 20),
                          ("sds_importance", "SDSB", 20)]:
        cols = [c for c in d.columns if c.startswith(stem)]
        assert len(cols) == n
        write(f"reierson_2020_{name}", d, cols, [1, 2, 3, 4, 5], ["cov_gender", "cov_age", "cov_simulation_experience"])


if __name__ == "__main__":
    main()
