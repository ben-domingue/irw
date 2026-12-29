#!/usr/bin/env python3
# Source: https://journals.plos.org/plosone/article?id=10.1371/journal.pone.0263110
# DOI: 10.1371/journal.pone.0263110
# Paper: Ilic-Zivojinovic et al. (2022), PLOS ONE 17(2), e0263110.
# Data: journal.pone.0263110.s003.xlsx
# License: CC BY 4.0 (stated on the article page; the data file is the article's own supporting information)
# Codebook: none
# Colorectal cancer patients in Serbia: 131 people, 30 of whom answered again (wave 2). FACT-C (36
# items, 0-4), EORTC QLQ-C30 (30 items; 1-28 on 1-4, 29 and 30 on 1-7) and DASS-42 (0-3).
# Direction is as answered: the paper reverses the physical and emotional well-being items only
# when it scores the FACT-C. C8 and C9 are asked only of people with a stoma.
# One dass40 cell holds 10, outside the 0-3 scale, and is dropped. The TS9 to TS40 columns are not
# explained in the article and are not carried.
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
CACHE = os.path.join(ROOT, "automated_finding", "runs", "raw_cache", "iliczivojinovic_2022_fact_c")
FILES = {
    "journal.pone.0263110.s003.xlsx": ("https://journals.plos.org/plosone/article/file?type=supplementary&id=10.1371/journal.pone.0263110.s003",
        "53ece87eaed2be28f8598cd8651964b6dc1a51136a03e5998e519ddd39862faa"),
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
    d = pd.read_excel(raw("journal.pone.0263110.s003.xlsx"))
    assert d.shape == (161, 152), d.shape
    d["wave"] = d["test retest"].astype(int)
    d["id"] = d["rbroj"].astype(int)                                  # a retest row is numbered N.1 after person N
    assert (d["wave"] == 1).sum() == 131 and d.loc[d["wave"] == 1, "id"].is_unique
    assert set(d.loc[d["wave"] == 2, "id"]) <= set(d.loc[d["wave"] == 1, "id"])
    d["cov_age"] = d["age"]
    covs = ["wave", "cov_age"]
    fact = [c for c in d.columns if re.fullmatch(r"(GP|GS|GE|GF|C)\d", c)]
    dass = [f"dass{i}" for i in range(1, 43)]
    qlq = [f"QLQ{i}" for i in range(1, 31)]
    assert len(fact) == 36 and d[qlq[:28]].max().max() <= 4
    write("iliczivojinovic_2022_fact_c", d, {c: c for c in fact}, [0, 1, 2, 3, 4], covs)
    write("iliczivojinovic_2022_qlq_c30", d, {c: c for c in qlq}, [1, 2, 3, 4, 5, 6, 7], covs)
    write("iliczivojinovic_2022_dass42", d, {c: c for c in dass}, [0, 1, 2, 3], covs)


if __name__ == "__main__":
    main()
