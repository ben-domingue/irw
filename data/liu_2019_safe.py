#!/usr/bin/env python3
# Source: https://journals.plos.org/plosone/article?id=10.1371/journal.pone.0214796
# DOI: 10.1371/journal.pone.0214796
# Paper: Liu & Ng (2019), PLOS ONE 14(4), e0214796.
# Data: journal.pone.0214796.s001.xlsx
# License: CC BY 4.0 (stated on the article page; the data file is the article's own supporting information)
# Codebook: none
# Stroke survivors in Hong Kong, 108 people, 20 of whom answered again (wave 2). Survey of
# Activities and Fear of Falling in the Elderly, the 11 activity items, 0-3.
# Item text: not shipped -- the file carries item numbers only.
# PII: no names, contact details, dates or locations in the file.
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
CACHE = os.path.join(ROOT, "automated_finding", "runs", "raw_cache", "liu_2019_safe")
FILES = {
    "journal.pone.0214796.s001.xlsx": ("https://journals.plos.org/plosone/article/file?type=supplementary&id=10.1371/journal.pone.0214796.s001",
        "d98b42192f6382e62d4dd11b81b17a3c66bffd9a8e6a32e1d856d0fe80eeb545"),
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
    d = pd.read_excel(raw("journal.pone.0214796.s001.xlsx"))
    assert d.shape == (108, 38), d.shape
    d["id"] = range(1, len(d) + 1)
    d["cov_age"] = d["Age"]
    d["cov_gender"] = d["Gender"].map({1: "male", 0: "female"})      # 71 men, the article's count
    keep = ["id", "cov_age", "cov_gender"]
    w1 = d[keep + [f"SAFE_Q{i}" for i in range(1, 12)]].assign(wave=1)
    w2 = d[keep + [f"Retest_Q{i}" for i in range(1, 12)]].rename(columns=lambda c: c.replace("Retest_Q", "SAFE_Q")).assign(wave=2)
    both = pd.concat([w1, w2], ignore_index=True)
    write("liu_2019_safe", both, {f"SAFE_Q{i}": f"SAFE_Q{i}" for i in range(1, 12)}, [0, 1, 2, 3], ["wave"] + keep[1:])


if __name__ == "__main__":
    main()
