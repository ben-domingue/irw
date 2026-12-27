#!/usr/bin/env python3
# Source: https://zenodo.org/records/17449102
# DOI: 10.5281/zenodo.17449102
# Hendraja, Y., Vandry, F., & Prasetyaji, E. (2025). Dataset of school studentsfor Analyzing of AI-Powered Online Learning Support Applications for Completing School Assignments Using the UTAUT Model [Data set]. Zenodo. https://doi.org/10.5281/zenodo.17449102
# Data: ons_Among_High_School_Students_for_Completing_School_Assignments_Using_the_UTAUT_Model.csv
# License: CC BY 4.0 (stated on the deposit)
# Codebook: none
# Answers run 1 to 5. Two experience items (EXP1, EXP2) are too few for a table.
# Item codes and construct names follow the code prefixes of the file and the title of the study.
# Item text: not shipped -- the scales are published ones or adapted from them, with no grant found; the file has item codes only.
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
CACHE = os.path.join(ROOT, "automated_finding", "runs", "raw_cache", "hendraja_2025_ai_learning")
FILES = {
    'ons_Among_High_School_Students_for_Completing_School_Assignments_Using_the_UTAUT_Model.csv': ('https://zenodo.org/api/records/17449102/files/Data%20for%20Journal%20Acceptance%20Analysis%20of%20AI-Powered%20Online%20Learning%20Support%20Applications%20Among%20High%20School%20Students%20for%20Completing%20School%20Assignments%20Using%20the%20UTAUT%20Model.csv/content',
        'e4b9d1cbd0c0fd1c928ca60cec154405dda17b9d3bfb4f9559de1fc9f1e29436'),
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
    d = pd.read_csv(raw('ons_Among_High_School_Students_for_Completing_School_Assignments_Using_the_UTAUT_Model.csv'), sep=";")
    assert len(d) == 474
    d["id"] = range(1, 475)
    covs = []
    write("hendraja_2025_ai_learning_pe", d, [f"PE{i}" for i in range(1, 4)], list(range(1, 6)), covs)
    write("hendraja_2025_ai_learning_ee", d, [f"EE{i}" for i in range(1, 4)], list(range(1, 6)), covs)
    write("hendraja_2025_ai_learning_si", d, [f"SI{i}" for i in range(1, 4)], list(range(1, 6)), covs)
    write("hendraja_2025_ai_learning_fc", d, [f"FC{i}" for i in range(1, 4)], list(range(1, 6)), covs)
    write("hendraja_2025_ai_learning_hm", d, [f"HM{i}" for i in range(1, 4)], list(range(1, 6)), covs)
    write("hendraja_2025_ai_learning_habit", d, [f"HB{i}" for i in range(1, 4)], list(range(1, 6)), covs)
    write("hendraja_2025_ai_learning_bi", d, [f"BI{i}" for i in range(1, 4)], list(range(1, 6)), covs)
    write("hendraja_2025_ai_learning_use", d, [f"UB{i}" for i in range(1, 4)], list(range(1, 6)), covs)


if __name__ == "__main__":
    main()
