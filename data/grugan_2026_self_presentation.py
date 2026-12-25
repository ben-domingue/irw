#!/usr/bin/env python3
# Source: https://figshare.northumbria.ac.uk/articles/dataset/34094325
# DOI: 10.25398/rd.northumbria.34094325
# Paper: Grugan (2026), Data, code, and supplementary material for The Perfectionistic Self-Presentation-Short Form: Further Psychometric Validation, Northumbria University.
# Data: students_data.csv, non_students_data.csv
# License: CC BY 4.0
# Codebook: https://api.figshare.com/v2/file/download/69852744
# UK university students (537) and community adults (353). Perfectionistic Self-Presentation Scale
# (27 items, 1-7), hiding effort (4, 1-7), short Social Interaction Anxiety Scale (items 1-6,
# 1-5), short Social Phobia Scale (items 7-12, 1-5) and a 15-item short Multidimensional
# Perfectionism Scale (1-7).
# Direction is as answered. The author's cleaning script reverses PSPS items 1, 11, 16, 18 and 22
# when scoring.
# These are the files before the author removed outliers. The free-text profession, course and
# gender fields and the unlabelled gender codes are not carried.
# Item text: not shipped -- the deposit has item numbers only.
# PII: no names, contact details, dates or locations in the file.
# id is the row position in the source file; resp is as recorded unless stated above.

import hashlib
import os
import sys
import urllib.request

import pandas as pd

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from irw_validate._checks import run_qc  # noqa: E402

OUT = os.path.join(ROOT, "automated_finding", "irw_output")
CACHE = os.path.join(ROOT, "automated_finding", "runs", "raw_cache", "grugan_2026_self_presentation")
FILES = {
    "students_data.csv": ("https://api.figshare.com/v2/file/download/69852666",
        "ad33bc3cf4d6e3595137ca3b391c05b9d7c04149996b3bae126460e451b8396c"),
    "non_students_data.csv": ("https://api.figshare.com/v2/file/download/69852660",
        "3471dc38f210061d91feb47ab81a736bdad7a8fc9844aaf604b251368871fb0b"),
}


def raw(name):
    """Download once, check the sha256, return the local path."""
    url, sha = FILES[name]
    os.makedirs(CACHE, exist_ok=True)
    path = os.path.join(CACHE, name)
    if not os.path.exists(path):
        req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 (research data)"})
        with urllib.request.urlopen(req, timeout=300) as r, open(path, "wb") as fh:
            fh.write(r.read())
    with open(path, "rb") as fh:
        assert hashlib.sha256(fh.read()).hexdigest() == sha, name + " changed at the source"
    return path


def write(table, wide, items, allowed, covs):
    """Melt `items` ({source column: item code}) and write one IRW table."""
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
    long = long[["id", "item", "resp"] + covs].sort_values(["id", "item"])
    assert not long.duplicated(["id", "item"] + (["wave"] if "wave" in covs else [])).any()
    assert long["id"].nunique() >= 100 and long["item"].nunique() == len(items)
    fails = [c for c in run_qc(long, permitted_values=allowed) if c.status == "fail"]
    assert not fails, fails
    os.makedirs(OUT, exist_ok=True)
    long.to_csv(os.path.join(OUT, table + ".csv"), index=False)
    print(f"{table}: {long['id'].nunique()} ids, {long['item'].nunique()} items, {len(long)} rows")


def main():
    s, a = pd.read_csv(raw("students_data.csv")), pd.read_csv(raw("non_students_data.csv"))
    assert s.shape == (537, 69) and a.shape == (353, 69)
    s["id"] = [f"S{i}" for i in range(1, len(s) + 1)]
    a["id"] = [f"A{i}" for i in range(1, len(a) + 1)]
    s["cov_study"], a["cov_study"] = "students", "community adults"
    d = pd.concat([s, a], ignore_index=True)
    d["cov_age"] = d["Age"]
    covs = ["cov_study", "cov_age"]
    for table, prefix, numbers, top in [
        ("self_presentation", "PSPS_", range(1, 28), 7),
        ("hiding_effort", "PSP.HE.S_", range(1, 5), 7),
        ("sias6", "Social.Anxiety._", range(1, 7), 5),
        ("sps6", "Social.Anxiety._", range(7, 13), 5),
        ("perfectionism", "Perfectionism_", range(1, 16), 7),
    ]:
        items = {f"{prefix}{i}": f"{prefix.replace('.', '')}{i}" for i in numbers}
        write("grugan_2026_" + table, d, items, list(range(1, top + 1)), covs)


if __name__ == "__main__":
    main()
