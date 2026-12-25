#!/usr/bin/env python3
# Source: https://journals.plos.org/plosone/article?id=10.1371/journal.pone.0327035
# DOI: 10.1371/journal.pone.0327035
# Paper: Tang, Zhu, Qiu, Qiu, Lei & Mao (2025), PLOS ONE 20(7), e0327035.
# Data: S1_Data.xlsx
# License: CC BY 4.0 (stated on the article page; the data file is the article's own supporting information)
# Codebook: none
# Chinese version of the Resilience Scale for Kidney Transplantation, 26 items, 1 (strongly
# disagree) to 4 (strongly agree). 358 kidney transplant recipients. Q32 to Q34 describe anxiety
# and are as answered.
# cov_repeated_row marks the 1 row(s) that repeat an earlier row's varied answers to every item.
# Item codes are Q plus the question number in the source header. The other background questions
# are coded without a key.
# Item text: not shipped -- the Chinese statements are the column headers of the source file; rights to the scale were not checked.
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
CACHE = os.path.join(ROOT, "automated_finding", "runs", "raw_cache", "tang_2025_rs_ktpl")
FILES = {
    "S1_Data.xlsx": ("https://journals.plos.org/plosone/article/file?type=supplementary&id=10.1371/journal.pone.0327035.s001",
        "31b09042e7f9aeb4de29766bf866bee7d044abe5776831098c440e3786c6a0d6"),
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
    assert d.shape == (358, 44), d.shape
    d["id"] = range(1, len(d) + 1)
    d["cov_age"] = d[[c for c in d.columns if c.startswith("3、")][0]]
    # headers are "18、<statement>" to "43、<statement>"; the code is Q + that number
    cols = [c for c in d.columns if re.match(r"\d+、", c) and 18 <= int(c.split("、")[0]) <= 43]
    items = {c: "Q" + c.split("、")[0] for c in cols}
    assert len(items) == 26
    rep = d[cols].duplicated() & (d[cols].nunique(axis=1) >= 3)          # same varied answers as an earlier row
    assert rep.sum() == 1
    d["cov_repeated_row"] = rep.astype(int)
    write("tang_2025_rs_ktpl", d, items, [1, 2, 3, 4], ["cov_age", "cov_repeated_row"])


if __name__ == "__main__":
    main()
