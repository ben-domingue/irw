#!/usr/bin/env python3
# Source: https://journals.plos.org/plosone/article?id=10.1371/journal.pone.0227277
# DOI: 10.1371/journal.pone.0227277
# Paper: Komarc, Harbichová & Scheier (2020), PLOS ONE 15(1), e0227277.
# Data: journal.pone.0227277.s002.xlsx
# License: CC BY 4.0 (stated on the article page; the data file is the article's own supporting information)
# Codebook: none
# Physical education students in Prague, 456 people. Czech Sport Motivation Scale, 28 items, 1
# "does not correspond at all" to 7 "corresponds exactly".
# Item text: not shipped -- the article's S1 file prints the Czech and English items; rights to the wording were not checked.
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
CACHE = os.path.join(ROOT, "automated_finding", "runs", "raw_cache", "komarc_2020_sport_motivation")
FILES = {
    "journal.pone.0227277.s002.xlsx": ("https://journals.plos.org/plosone/article/file?type=supplementary&id=10.1371/journal.pone.0227277.s002",
        "a444b62ca48553ed2608e68054a8ca3fd19e0c18d0234a0c4d7ee5724c15a9d8"),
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
    d = pd.read_excel(raw("journal.pone.0227277.s002.xlsx"))
    d = d[d["ID"].notna()].reset_index(drop=True)                    # the first row describes the columns
    assert len(d) == 456, d.shape
    d["id"] = range(1, len(d) + 1)
    d["cov_age"] = pd.to_numeric(d["age"])
    d["cov_gender"] = d["gender"].map({0: "male", 1: "female"})
    write("komarc_2020_sport_motivation", d, {f"SMS{i}": f"SMS{i}" for i in range(1, 29)}, [1, 2, 3, 4, 5, 6, 7], ["cov_age", "cov_gender"])


if __name__ == "__main__":
    main()
