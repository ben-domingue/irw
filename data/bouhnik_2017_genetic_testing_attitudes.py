#!/usr/bin/env python3
# Source: https://journals.plos.org/plosone/article?id=10.1371/journal.pone.0178447
# DOI: 10.1371/journal.pone.0178447
# Paper: Bouhnik, N'Diaye, Evans, Harris, Tibben, van Asperen, Schmidtke, Nippert, Mancini & Julian-Reynier (2017), PLOS ONE 12(6), e0178447.
# Data: S1_File.xlsx
# License: CC BY 4.0 (stated on the article page; the data file is the article's own supporting information)
# Codebook: none
# Attitudes of French doctors to BRCA1/2 genetic testing: 14 expected outcomes (8 positive, 6
# negative) and one overall item, 0 (strongly disagree) to 4 (strongly agree). The 0-4 range is
# confirmed by the deposited subscale score, which equals the item mean over 4, times 100.
# cov_repeated_row marks any row that repeats an earlier row's varied answers to every item.
# Sex is coded 1/2 without a key and is not carried.
# Item text: not shipped -- the statements are in the article's Table 1.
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
CACHE = os.path.join(ROOT, "automated_finding", "runs", "raw_cache", "bouhnik_2017_genetic_testing_attitudes")
FILES = {
    "S1_File.xlsx": ("https://journals.plos.org/plosone/article/file?type=supplementary&id=10.1371/journal.pone.0178447.s001",
        "728de8a674124e66d9379ac62e0d409ff9ad895144324b1d2632a7c85a6cb42f"),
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
    assert d.shape == (751, 23), d.shape
    d["id"] = range(1, len(d) + 1)
    items = [f"Item{i}" for i in range(1, 16)]
    d[items] = d[items].where(d[items] != 9)                          # 9 = missing (2.1 to 6.5% per item in the paper)
    assert d["specialty"].value_counts().to_dict() == {3: 294, 1: 275, 2: 182}
    d["cov_specialty"] = d["specialty"].map({1: "general practitioner", 2: "breast specialist", 3: "gynaecologist-obstetrician"})
    d["cov_age"] = d["age"].where(d["age"] != 99)
    rep = d[items].duplicated() & (d[items].nunique(axis=1) >= 3)          # same varied answers as an earlier row
    assert rep.sum() == 1
    d["cov_repeated_row"] = rep.astype(int)
    write("bouhnik_2017_genetic_testing_attitudes", d, {c: c for c in items}, [0, 1, 2, 3, 4], ["cov_age", "cov_specialty", "cov_repeated_row"])


if __name__ == "__main__":
    main()
