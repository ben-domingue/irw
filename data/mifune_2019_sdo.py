#!/usr/bin/env python3
# Source: https://journals.plos.org/plosone/article?id=10.1371/journal.pone.0211379
# DOI: 10.1371/journal.pone.0211379
# Paper: Mifune, Inamasu, Kohama, Ohtsubo & Tago (2019), PLOS ONE 14(1), e0211379.
# Data: S1_Dataset.xlsx
# License: CC BY 4.0 (stated on the article page; the data file is the article's own supporting information)
# Codebook: none
# Japanese 16-item Social Dominance Orientation scale, 1-7, 819 crowd-sourced adults in Japan.
# SDO_9 to SDO_16 are the egalitarian items and are as answered: they correlate negatively with
# SDO_1 to SDO_8.
# cov_repeated_row marks the 3 row(s) that repeat an earlier row's varied answers to every item.
# The seven apology items are on two different scales and mix two topics; they are not built.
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
CACHE = os.path.join(ROOT, "automated_finding", "runs", "raw_cache", "mifune_2019_sdo")
FILES = {
    "S1_Dataset.xlsx": ("https://journals.plos.org/plosone/article/file?type=supplementary&id=10.1371/journal.pone.0211379.s001",
        "3f47e40afea96cc95846d21dbd57bd2956a25a17b40f5e7e820eab6a51b41042"),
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
    d = pd.read_excel(raw("S1_Dataset.xlsx"))
    assert d.shape == (819, 30), d.shape
    d["id"] = range(1, len(d) + 1)
    d["cov_age"] = d["Age"]
    d["cov_gender"] = d["Gender"].map({1: "male", 0: "female"})       # key given in the article
    items = [f"SDO_{i}" for i in range(1, 17)]
    rep = d[items].duplicated() & (d[items].nunique(axis=1) >= 3)          # same varied answers as an earlier row
    assert rep.sum() == 3
    d["cov_repeated_row"] = rep.astype(int)
    write("mifune_2019_sdo16", d, {c: c for c in items}, list(range(1, 8)), ["cov_age", "cov_gender", "cov_repeated_row"])


if __name__ == "__main__":
    main()
