#!/usr/bin/env python3
# Source: https://journals.plos.org/plosone/article?id=10.1371/journal.pone.0199235
# DOI: 10.1371/journal.pone.0199235
# Paper: Doi, Ito, Takebayashi, Muramatsu & Horikoshi (2018), PLOS ONE 13(7), e0199235.
# Data: S1_Dataset.xlsx
# License: CC BY 4.0 (stated on the article page; the data file is the article's own supporting information)
# Codebook: none; the column headers name the items
# Japanese PHQ-9, 0 (not at all) to 3 (nearly every day). 2,830 web-panel members: 619 with major
# depression, 576 social anxiety, 619 panic, 645 obsessive-compulsive disorder, 371 with none of
# these.
# Not carried: living area (a geographic code), marital status and child codes (undocumented), and
# the PHQ-9 total and cut-off.
# Item text: not shipped -- the deposit has item numbers only; the wording administered is the Japanese PHQ-9.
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
CACHE = os.path.join(ROOT, "automated_finding", "runs", "raw_cache", "doi_2018_phq9")
FILES = {
    "S1_Dataset.xlsx": ("https://journals.plos.org/plosone/article/file?type=supplementary&id=10.1371/journal.pone.0199235.s001",
        "8aaba8a2b62cffebc6cc80ed7274f493118930cd464e980d4999d18ca0698cad"),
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
    assert d.shape == (2830, 24), d.shape
    d["id"] = range(1, len(d) + 1)
    # 1,547 women and 1,283 men in the paper; asserted, so 1 = male, 2 = female.
    assert d["SEX"].value_counts().to_dict() == {2: 1547, 1: 1283}
    d["cov_gender"] = d["SEX"].map({1: "male", 2: "female"})
    d["cov_age"] = d["AGE"]
    dx = {"MDD": "cov_dx_mdd", "PD": "cov_dx_panic", "SAD": "cov_dx_social_anxiety", "OCD": "cov_dx_ocd"}
    d = d.rename(columns=dx)
    write("doi_2018_phq9", d, {f"PHQ-9_{i}": f"PHQ-9_{i}" for i in range(1, 10)}, [0, 1, 2, 3],
          ["cov_age", "cov_gender"] + list(dx.values()))


if __name__ == "__main__":
    main()
