#!/usr/bin/env python3
# Source: https://journals.plos.org/plosone/article?id=10.1371/journal.pone.0360002
# DOI: 10.1371/journal.pone.0360002
# Paper: Gurzyńska, Kucka, Trzciński, Topolska, Nowicka-Sauer & Sobczak (2026), PLOS ONE 21(10), e0360002.
# Data: S1_Dataset.xlsx
# License: CC BY 4.0 (stated on the article page; the data file is the article's own supporting information)
# Codebook: none; value labels for the background columns are written in their headers
# Polish Mini-COPE (28 items, 0-3; the article text says 30, the file and its 14 two-item subscales
# have 28) and SPP-25 resilience scale (0-4). 607 students, mostly at the Medical University of
# Gdansk.
# PSS-10 not built: all ten items correlate positively, so items 4, 5, 7 and 8 were probably
# reversed before deposit, and there is no wording or raw data to check that against.
# Not carried: subscale means, totals, sten scores, university and field of study.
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
CACHE = os.path.join(ROOT, "automated_finding", "runs", "raw_cache", "gurzynska_2026_stress_coping")
FILES = {
    "S1_Dataset.xlsx": ("https://journals.plos.org/plosone/article/file?type=supplementary&id=10.1371/journal.pone.0360002.s001",
        "64e6680c4fd137f8260249a890191dd6499f1b25156329a92d920a4248532415"),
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
    assert d.shape == (607, 114), d.shape
    d["id"] = range(1, len(d) + 1)
    sex = [c for c in d.columns if c.startswith("1 SEX")][0]          # "1: female / 2: male"
    d["cov_gender"] = d[sex].map({1: "female", 2: "male"})            # codes 3 and 4 are not documented
    d["cov_age"] = d["2 AGE"]
    d["cov_study_year"] = d["3 YEAR OF STUDY"]
    covs = ["cov_age", "cov_gender", "cov_study_year"]
    for table, name, n, top in [("gurzynska_2026_minicope", "MINI-COPE", 28, 3),
                                ("gurzynska_2026_spp25", "SPP-25", 25, 4)]:
        write(table, d, {f"{name} ITEM {i}": f"{name}_{i}" for i in range(1, n + 1)}, list(range(top + 1)), covs)


if __name__ == "__main__":
    main()
