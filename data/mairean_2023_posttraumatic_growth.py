#!/usr/bin/env python3
# Source: https://zenodo.org/records/10072515
# DOI: 10.5281/zenodo.10072515
# Paper: Mairean (2023), Posttraumatic stress symptoms and posttraumatic growth. The mediating role of cognitive coping, Zenodo dataset.
# Data: database.sav
# License: CC BY 4.0
# Codebook: none
# 212 Romanian adults who reported a traumatic event in the last three years. Cognitive Emotion
# Regulation Questionnaire (36 items, 1-5), a 20-item posttraumatic stress symptom scale (1-5) and
# the Posttraumatic Growth Inventory (21 items, 0-5).
# Gender and other background columns have no key and are not carried.
# Item text: not shipped -- the deposit has item numbers only.
# PII: no names, contact details, dates or locations in the file.
# id is the row position in the source file; resp is as recorded unless stated above.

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
CACHE = os.path.join(ROOT, "automated_finding", "runs", "raw_cache", "mairean_2023_posttraumatic_growth")
FILES = {
    "database.sav": ("https://zenodo.org/api/records/10072515/files/database.sav/content",
        "c951307c7fbf34fd3631a62b6ded30156539ef7ae4183eabcbad6db5210f1d96"),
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
    d, m = pyreadstat.read_sav(raw("database.sav"))
    assert d.shape == (212, 102), d.shape
    d["id"] = range(1, len(d) + 1)
    d["cov_age"] = d["varsta"]
    write("mairean_2023_cerq", d, {f"cerq{i}": f"cerq{i}" for i in range(1, 37)}, [1, 2, 3, 4, 5], ["cov_age"])
    write("mairean_2023_pcl5", d, {f"ptsd{i}": f"ptsd{i}" for i in range(1, 21)}, [1, 2, 3, 4, 5], ["cov_age"])
    write("mairean_2023_ptgi", d, {f"ptgi{i}": f"ptgi{i}" for i in range(1, 22)}, [0, 1, 2, 3, 4, 5], ["cov_age"])


if __name__ == "__main__":
    main()
