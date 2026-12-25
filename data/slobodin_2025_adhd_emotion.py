#!/usr/bin/env python3
# Source: https://journals.plos.org/plosone/article?id=10.1371/journal.pone.0337454
# DOI: 10.1371/journal.pone.0337454
# Paper: Slobodin, Har Sinay & Zohar (2025), PLOS ONE 20(12), e0337454.
# Data: S1_File.xls
# License: CC BY 4.0 (stated on the article page; the data file is the article's own supporting information)
# Codebook: none
# 176 Israeli women aged 20 to 30 with and without an ADHD diagnosis, Hebrew versions: ASRS (18
# items, 1-5), two BRIEF-A subscales (shift and working memory, 14 items, 1-3), DERS-16 (1-5),
# TAS-20 (column prefix TASS, 1-5) and PANAS (1-5).
# Answers are as given; the file's reversed copies (*R) are not used. Not built: the CERI block,
# which the article does not describe, and the Reading the Mind in the Eyes answers (RTMITE),
# which are option choices without a scoring key.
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
CACHE = os.path.join(ROOT, "automated_finding", "runs", "raw_cache", "slobodin_2025_adhd_emotion")
FILES = {
    "S1_File.xls": ("https://journals.plos.org/plosone/article/file?type=supplementary&id=10.1371/journal.pone.0337454.s002",
        "41f99b2cd3d290d9852de2e96f77e33255928a5c0b1c3fe44f34cb9278f06982"),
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
    d = pd.read_excel(raw("S1_File.xls"), engine="xlrd")
    assert d.shape[0] == 176, d.shape
    d["id"] = range(1, len(d) + 1)
    assert d["adhd"].value_counts().to_dict() == {2: 94, 1: 82}        # 82 diagnosed, 94 not, in the paper
    d["cov_adhd_diagnosis"] = d["adhd"].map({1: "yes", 2: "no"})
    d["cov_age"] = d["age"]
    d["cov_years_education"] = d["years_study"].where(d["years_study"] > 0)
    covs = ["cov_age", "cov_years_education", "cov_adhd_diagnosis"]
    for table, p, n, top in [("asrs", "ASRS", 18, 5), ("brief_a", "BRIEF", 14, 3), ("ders16", "DERS", 16, 5),
                             ("tas20", "TASS", 20, 5), ("panas", "PANAS", 20, 5)]:
        write("slobodin_2025_" + table, d, {f"{p}_{i}": f"{p}_{i}" for i in range(1, n + 1)}, list(range(1, top + 1)), covs)


if __name__ == "__main__":
    main()
