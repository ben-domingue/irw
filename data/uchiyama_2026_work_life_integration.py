#!/usr/bin/env python3
# Source: https://journals.plos.org/plosone/article?id=10.1371/journal.pone.0356695
# DOI: 10.1371/journal.pone.0356695
# Paper: Uchiyama, Takagi, Wakashima, Sunaga, Hoshino, Nonaka & Kumar (2026), PLOS ONE 21(9), e0356695.
# Data: S1_Data.xlsx
# License: CC BY 4.0 (stated on the article page; the data file is the article's own supporting information)
# Codebook: none; the headers name the columns, and the scale is printed in S1 and S2 Appendix
# 704 employees in Japan. Work-Life Integration Scale (17 items, 1-7), Work-Family Enrichment (18,
# 1-5), Work-Family Conflict (18, 1-5), job satisfaction and family satisfaction (3 each, 1-5) and
# K6 (6, 1 none of the time to 5 all of the time). The third satisfaction item is negatively
# worded.
# cov_repeated_row marks the one row that repeats an earlier row's 65 answers. Sex is coded 0/1
# without a key and is not carried.
# Item text: not shipped -- the Work-Life Integration Scale is printed in S1 (Japanese) and S2 (English) Appendix; the other scales are not in the deposit.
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
CACHE = os.path.join(ROOT, "automated_finding", "runs", "raw_cache", "uchiyama_2026_work_life_integration")
FILES = {
    "S1_Data.xlsx": ("https://journals.plos.org/plosone/article/file?type=supplementary&id=10.1371/journal.pone.0356695.s003",
        "5cac327e80d6c7974f3fe9db1463f67c36164900d7d4f888fac7f954703a4aea"),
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
    assert d.shape == (704, 96), d.shape
    d["id"] = range(1, len(d) + 1)
    d["cov_age"] = d["age"]
    sets = [("wlis", "WLI_", 17, 7), ("work_family_enrichment", "WFE_", 18, 5), ("work_family_conflict", "WFC_", 18, 5),
            ("job_satisfaction", "Job Satisfaction_", 3, 5), ("family_satisfaction", "Family Satisfaction_", 3, 5),
            ("k6", "K6_", 6, 5)]
    every = [f"{p}{i}" for _, p, n, _ in sets for i in range(1, n + 1)]
    rep = d[every].duplicated() & (d[every].nunique(axis=1) >= 3)     # same varied answers as an earlier row
    assert rep.sum() == 1
    d["cov_repeated_row"] = rep.astype(int)
    for name, p, n, top in sets:
        write("uchiyama_2026_" + name, d, {f"{p}{i}": f"{p}{i}".replace(" ", "") for i in range(1, n + 1)},
              list(range(1, top + 1)), ["cov_age", "cov_repeated_row"])


if __name__ == "__main__":
    main()
