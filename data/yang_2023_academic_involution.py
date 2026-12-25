#!/usr/bin/env python3
# Source: https://doi.org/10.3389/fpsyg.2023.1135658.s001
# DOI: 10.3389/fpsyg.2023.1135658
# Paper: Yang, Peng, Li, Lu, Wang, Chen & Zhong (2023), Frontiers in Psychology 14, 1135658.
# Data: Table_1.xlsx
# License: CC BY 4.0
# Codebook: none
# Academic Involution Scale for College Students, 16 items, 1-5, 637 students of one university in
# northern China.
# cov_repeated_row marks 6 rows that repeat an earlier row's varied answers to all 16 items.
# Item text: not shipped -- the file has item codes only; see the article.
# PII: no names, contact details, dates or locations in the file.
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
CACHE = os.path.join(ROOT, "automated_finding", "runs", "raw_cache", "yang_2023_academic_involution")
FILES = {
    "Table_1.xlsx": ("https://ndownloader.figshare.com/files/39349820",
        "faae1be31896f53670cfaf315268ea834ddcd8ef02d36c7c76f43da2995a4c06"),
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
    d = pd.read_excel(raw("Table_1.xlsx"))
    assert d.shape == (637, 17), d.shape
    d["id"] = range(1, len(d) + 1)
    d["cov_education"] = d["EDU"].str.lower()
    items = [c for c in d.columns if re.fullmatch(r"[LAR]\d", c)]
    assert len(items) == 16
    rep = d[items].duplicated() & (d[items].nunique(axis=1) >= 3)
    assert rep.sum() == 6
    d["cov_repeated_row"] = rep.astype(int)
    write("yang_2023_academic_involution", d, {c: c for c in items}, [1, 2, 3, 4, 5], ["cov_education", "cov_repeated_row"])


if __name__ == "__main__":
    main()
