#!/usr/bin/env python3
# Source: https://journals.plos.org/plosone/article?id=10.1371/journal.pone.0205606
# DOI: 10.1371/journal.pone.0205606
# Paper: Bieliński, Lesiewska, Bielińska, Liebert, Mieczkowski, Sopońska-Brzoszczyk, Brzoszczyk, Kłopocka & Borkowska (2018), PLOS ONE 13(11), e0205606.
# Data: S1_File.xlsx
# License: CC BY 4.0 (stated on the article page; the data file is the article's own supporting information)
# Codebook: none
# TEMPS-A affective temperament questionnaire, 110 yes/no items (1/0), Polish patients with
# inflammatory bowel disease. TEMPS_84 was answered by about half the sample.
# HADS and the disease activity scales are deposited as totals or clinical ratings only.
# Item text: not shipped -- the deposit has item numbers only.
# PII: none found (all columns read; no names, emails, dates of birth or free-text identifiers).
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
CACHE = os.path.join(ROOT, "automated_finding", "runs", "raw_cache", "bielinski_2018_temps_a")
FILES = {
    "S1_File.xlsx": ("https://journals.plos.org/plosone/article/file?type=supplementary&id=10.1371/journal.pone.0205606.s001",
        "f254ee75d873ee942cb1f84a905efd71d1ade09a78bf73080853b27907df2397"),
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
    assert not long.duplicated(["id", "item"]).any()
    assert long["id"].nunique() >= 100 and long["item"].nunique() == len(items)
    fails = [c for c in run_qc(long, permitted_values=allowed) if c.status == "fail"]
    assert not fails, fails
    os.makedirs(OUT, exist_ok=True)
    long.to_csv(os.path.join(OUT, table + ".csv"), index=False)
    print(f"{table}: {long['id'].nunique()} ids, {long['item'].nunique()} items, {len(long)} rows")


def main():
    d = pd.read_excel(raw("S1_File.xlsx"))
    assert d.shape == (128, 114), d.shape
    d["id"] = range(1, len(d) + 1)
    d["cov_age"] = d["age"]
    d["cov_gender"] = d["gender"].map({1: "male", 0: "female"})       # key in the header of the article's S2 File
    dx = [c for c in d.columns if c.startswith("disease")][0]         # "disease CD-1; CU-2"
    d["cov_diagnosis"] = d[dx].map({1: "Crohn's disease", 2: "ulcerative colitis"})
    items = {c: c for c in d.columns if c.startswith("TEMPS")}
    assert len(items) == 110
    write("bielinski_2018_temps_a", d, items, [0, 1], ["cov_age", "cov_gender", "cov_diagnosis"])


if __name__ == "__main__":
    main()
