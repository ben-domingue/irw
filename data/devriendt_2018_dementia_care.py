#!/usr/bin/env python3
# Source: https://journals.plos.org/plosone/article?id=10.1371/journal.pone.0191440
# DOI: 10.1371/journal.pone.0191440
# Paper: De Vriendt, Cornelis, Desmet, Vanbosseghem & Van de Velde (2018), PLOS ONE 13(2), e0191440.
# Data: S1_Dataset.xlsx
# License: CC BY 4.0 (stated on the article page; the data file is the article's own supporting information)
# Codebook: none for the background columns; the scale itself is the article's S1 File
# Bio-Psycho-Social-Dementia-Care scale: 31 statements in five subscales (BPS1 networking, BPS2
# using the expertise of the person with dementia, BPS3 assessment and reporting, BPS4
# professional knowledge, BPS5 using the environment), 1 (totally disagree) to 5 (totally agree).
# 415 of the 457 health professionals in the file answered it.
# cov_repeated_row marks the one row that repeats an earlier row's 31 answers. The other
# background columns are coded without a key and are not carried.
# Item text: shipped (English, article's S1 File). The letters do not follow the printed order; Table 3's means tie them.
# PII: none found (all columns read; no names, emails, dates of birth or free-text identifiers).
# id is the row position in the source file; resp is as recorded unless stated above.

import hashlib
import os
import re
import sys
import urllib.request

import pandas as pd

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from irw_validate._checks import run_qc  # noqa: E402

OUT = os.path.join(ROOT, "automated_finding", "irw_output")
CACHE = os.path.join(ROOT, "automated_finding", "runs", "raw_cache", "devriendt_2018_dementia_care")
FILES = {
    "S1_Dataset.xlsx": ("https://journals.plos.org/plosone/article/file?type=supplementary&id=10.1371/journal.pone.0191440.s001",
        "c964e5edc61b7dd40d2221ab52ae5486c42a5bc380b31ceee58ceeacc5f22fd3"),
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
    assert d.shape == (457, 102), d.shape
    d["id"] = range(1, len(d) + 1)
    d["cov_age"] = d["age"]
    items = [c for c in d.columns if re.match(r"BPS\d[a-g]$", c)]
    assert len(items) == 31
    full = d[items].dropna(how="all")
    rep = full.duplicated() & (full.nunique(axis=1) >= 3)             # same varied answers as an earlier row
    d["cov_repeated_row"] = rep.reindex(d.index, fill_value=False).astype(int)
    assert d["cov_repeated_row"].sum() == 1
    write("devriendt_2018_bps_dementia_care", d, {c: c for c in items}, [1, 2, 3, 4, 5], ["cov_age", "cov_repeated_row"])


if __name__ == "__main__":
    main()
