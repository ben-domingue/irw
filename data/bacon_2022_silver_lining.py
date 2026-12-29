#!/usr/bin/env python3
# Source: https://zenodo.org/records/5894919
# DOI: 10.5281/zenodo.5894919
# Paper: Bacon, Hughes, Puskas & Hyland (2022), Silver Linings in Covid-19, Zenodo dataset.
# Data: Covid_wellbeing_growth.sav
# License: CC BY 4.0
# Codebook: none
# 374 adults in two studies during the Covid-19 pandemic. Silver Lining Questionnaire (38 items,
# 0/1) and WHO-5 Well-Being Index (0-5).
# The 44 Big Five Inventory items are not built: reversed items are already recoded and the file
# does not say which.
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
CACHE = os.path.join(ROOT, "automated_finding", "runs", "raw_cache", "bacon_2022_silver_lining")
FILES = {
    "Covid_wellbeing_growth.sav": ("https://zenodo.org/api/records/5894919/files/Covid%20wellbeing%20growth.sav/content",
        "ebc685b55c9aba038d3d12d12a3994b477e7bc1300c9686761c9157356f8467a"),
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
    d, m = pyreadstat.read_sav(raw("Covid_wellbeing_growth.sav"))
    assert d.shape == (374, 100), d.shape
    d["id"] = range(1, len(d) + 1)
    d["cov_age"] = d["age"]
    d["cov_gender"] = d["sex"].map(m.variable_value_labels["sex"])
    d["cov_study"] = d["study"].astype(int)
    covs = ["cov_age", "cov_gender", "cov_study"]
    write("bacon_2022_silver_lining", d, {f"SLQ{i}": f"SLQ{i}" for i in range(1, 39)}, [0, 1], covs)
    write("bacon_2022_who5", d, {f"WHO{i}": f"WHO{i}" for i in range(1, 6)}, [0, 1, 2, 3, 4, 5], covs)


if __name__ == "__main__":
    main()
