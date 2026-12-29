#!/usr/bin/env python3
# Source: https://zenodo.org/records/7614459
# DOI: 10.1186/s40359-023-01359-0
# Paper: Maftei & Măirean (2023), BMC Psychology 11, 332.
# Data: BD_Phubbees.sav
# License: CC BY 4.0
# Codebook: none
# 730 Romanian adults. DASS-21 (1-5 here), perceived phubbing (22 items, 1-5), Satisfaction With
# Life (1-7) and an 8-item loneliness scale (1-4). OH1, lf1 and SG1 are the columns
# OTHERS.PHUBBING, life.satisfaction1 and Singuratate1.
# SG3 and SG6 run opposite to the other loneliness items and are as answered.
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
CACHE = os.path.join(ROOT, "automated_finding", "runs", "raw_cache", "maftei_2023_phubbing")
FILES = {
    "BD_Phubbees.sav": ("https://zenodo.org/api/records/7614459/files/BD%20Phubbees.sav/content",
        "eb76da20dd68accca3dff4971f86a30aee9888d72a9031fdeee1f1eefc485837"),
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
    d, m = pyreadstat.read_sav(raw("BD_Phubbees.sav"))
    assert d.shape == (730, 67), d.shape
    d["id"] = range(1, len(d) + 1)
    d["cov_age"] = d["varsta"]
    d["cov_gender"] = d["gen"].map({0: "female", 1: "male"})
    # the first item of three scales has a long name in the file
    first = {"OTHERS.PHUBBING": "OH1", "life.satisfaction1": "lf1", "Singuratate1": "SG1"}
    d = d.rename(columns=first)
    for table, p, n, top in [("dass21", "das", 21, 5), ("perceived_phubbing", "OH", 22, 5), ("swls", "lf", 5, 7), ("loneliness", "SG", 8, 4)]:
        write("maftei_2023_" + table, d, {f"{p}{i}": f"{p}{i}" for i in range(1, n + 1)}, list(range(1, top + 1)), ["cov_age", "cov_gender"])


if __name__ == "__main__":
    main()
