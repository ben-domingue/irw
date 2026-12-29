#!/usr/bin/env python3
# Source: https://journals.plos.org/plosone/article?id=10.1371/journal.pone.0232223
# DOI: 10.1371/journal.pone.0232223
# Paper: Ibrahim et al. (2020), PLOS ONE 15(5), e0232223.
# Data: journal.pone.0232223.s002.xlsx
# License: CC BY 4.0 (stated on the article page; the data file is the article's own supporting information)
# Codebook: none
# Hausa-speaking adults in Nigeria with chronic low back pain, 200 people, 100 of whom answered
# again (wave 2). SF-12 raw answers; the number of options differs by item (2, 3, 5 or 6) and
# direction is as answered.
# These are the same 200 people as ibrahim_2021_back_beliefs, in the same order.
# Item text: not shipped -- the file carries item numbers only.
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
CACHE = os.path.join(ROOT, "automated_finding", "runs", "raw_cache", "ibrahim_2020_sf12")
FILES = {
    "journal.pone.0232223.s002.xlsx": ("https://journals.plos.org/plosone/article/file?type=supplementary&id=10.1371/journal.pone.0232223.s002",
        "eabf4b87c234d0ce7b9ad7bb9c30a884fbead0060013d7d68cfc75e87f6f6654"),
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
    d = pd.read_excel(raw("journal.pone.0232223.s002.xlsx"))
    assert d.shape == (200, 52), d.shape
    d["id"] = range(1, len(d) + 1)
    d["cov_age"] = d["Age"]
    d["cov_gender"] = d["Gender"].map({"M": "male", "F": "female"})
    d["cov_habitation"] = d["Habitation"].str.strip().str.lower()
    keep = ["id", "cov_age", "cov_gender", "cov_habitation"]
    w1 = d[keep + [f"Q{i}" for i in range(1, 13)]].assign(wave=1)
    w2 = d[keep + [f"Q{i}R" for i in range(1, 13)]].rename(columns=lambda c: re.sub(r"^(Q\d+)R$", r"\1", c)).assign(wave=2)
    both = pd.concat([w1, w2], ignore_index=True)
    write("ibrahim_2020_sf12", both, {f"Q{i}": f"Q{i}" for i in range(1, 13)}, [1, 2, 3, 4, 5, 6], ["wave"] + keep[1:])


if __name__ == "__main__":
    main()
