#!/usr/bin/env python3
# Source: https://journals.plos.org/plosone/article?id=10.1371/journal.pone.0246294
# DOI: 10.1371/journal.pone.0246294
# Paper: Souza, Pereira, de Moura, Díaz, da Cruz & Aparecido Da Silva (2021), PLOS ONE 16(2), e0246294.
# Data: S1_Data.xlsx
# License: CC BY 4.0 (stated on the article page; the data file is the article's own supporting information)
# Codebook: none
# Brazilian version of the Chronic Pain Coping Inventory, 70 items: on how many of the last 7 days
# each strategy was used (0-7). 705 outpatients with chronic pain. The item codes carry the
# subscale.
# cov_repeated_row marks the 13 row(s) that repeat an earlier row's varied answers to every item.
# Not carried: interviewer, the site's patient number (ID), and sex, marital status and pain
# columns, which have no key.
# Item text: not shipped -- the Chronic Pain Coping Inventory is copyrighted by Psychological Assessment Resources (stated in the article).
# PII: a patient number (ID) is replaced by the row index; no names or dates.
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
CACHE = os.path.join(ROOT, "automated_finding", "runs", "raw_cache", "souza_2021_cpci")
FILES = {
    "S1_Data.xlsx": ("https://journals.plos.org/plosone/article/file?type=supplementary&id=10.1371/journal.pone.0246294.s001",
        "801e2395a7e5875d5dd48a65222e1689ec450ddd0121027cb7af364feb2bcbfd"),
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
    d = pd.read_excel(raw("S1_Data.xlsx"))
    assert d.shape == (705, 87), d.shape
    d["id"] = range(1, len(d) + 1)
    d["cov_age"] = d["AGE"]
    items = [c for c in d.columns if c.startswith("CPCI") and "SUBSCALE" not in c]
    assert len(items) == 70
    assert (d[items] == 99).sum().sum() == 69                         # 99 = missing (under 1%, as in the paper)
    d[items] = d[items].where(d[items] != 99)
    rep = d[items].duplicated() & (d[items].nunique(axis=1) >= 3)          # same varied answers as an earlier row
    assert rep.sum() == 13
    d["cov_repeated_row"] = rep.astype(int)
    write("souza_2021_cpci", d, {c: c for c in items}, list(range(8)), ["cov_age", "cov_repeated_row"])


if __name__ == "__main__":
    main()
