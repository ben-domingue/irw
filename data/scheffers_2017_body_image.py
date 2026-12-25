#!/usr/bin/env python3
# Source: https://journals.plos.org/plosone/article?id=10.1371/journal.pone.0181908
# DOI: 10.1371/journal.pone.0181908
# Paper: Scheffers, van Duijn, Bosscher, Wiersma, Schoevers & van Busschbach (2017), PLOS ONE 12(7), e0181908.
# Data: S1_Datafile.sav, S2_Datafile.sav
# License: CC BY 4.0 (stated on the article page; the data file is the article's own supporting information)
# Codebook: none; Dutch variable and value labels in the .sav files
# Dutch Dresden Body Image Questionnaire, 35 items, 1 (not at all) to 5 (completely), given to two
# samples (761 and 227 adults): one table with cov_study. The Rosenberg scale (1-4) was given to
# sample 2 only.
# Sample 1 holds the 11 negatively worded items only as reversed copies (rDKB*, 1-5); they are
# turned back with 6 - x so that both samples hold the answers as given. Sample 2 holds the raw
# answers, which are used. Its own reversed copies were computed as 5 - x and are not.
# Zeros (one DBIQ cell, four Rosenberg cells) are outside the scale and are dropped.
# Item text: not shipped -- the Dutch stems are in the variable labels, but the rights to the Dresden Body Image Questionnaire were not checked.
# PII: sample 2 has a respondent `code` number; it is not carried. No other identifiers.
# id is the row position in the source file; resp is as recorded unless stated above.

import hashlib
import os
import sys
import urllib.request

import pandas as pd
import pyreadstat

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from irw_validate._checks import run_qc  # noqa: E402

OUT = os.path.join(ROOT, "automated_finding", "irw_output")
CACHE = os.path.join(ROOT, "automated_finding", "runs", "raw_cache", "scheffers_2017_body_image")
FILES = {
    "S1_Datafile.sav": ("https://journals.plos.org/plosone/article/file?type=supplementary&id=10.1371/journal.pone.0181908.s006",
        "b01a0cead6c86a405f9cfcf11010345fa06891a6513d55eefe69718c5a0c3891"),
    "S2_Datafile.sav": ("https://journals.plos.org/plosone/article/file?type=supplementary&id=10.1371/journal.pone.0181908.s007",
        "d852cd2409fcf71f80b6655a9dde38585be5d9d5b77f2cfce779bc62f7b49be4"),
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


REVERSED = [2, 3, 6, 15, 18, 19, 23, 24, 26, 28, 30]


def main():
    a, _ = pyreadstat.read_sav(raw("S1_Datafile.sav"))
    b, _ = pyreadstat.read_sav(raw("S2_Datafile.sav"))
    assert a.shape == (761, 56) and b.shape == (227, 83), (a.shape, b.shape)
    a["id"] = [f"s1_{i}" for i in range(1, len(a) + 1)]
    b["id"] = [f"s2_{i}" for i in range(1, len(b) + 1)]
    a["cov_study"], b["cov_study"] = "sample 1", "sample 2"
    a["cov_gender"] = a["sex"].map({1: "male", 2: "female"})
    b["cov_gender"] = b["sekse"].map({1: "female", 2: "male"})       # the two files code sex in opposite order
    assert (a["cov_gender"] == "female").sum() == 433 and (b["cov_gender"] == "female").sum() == 150  # as in the paper
    a["cov_age"], b["cov_age"] = a["age"], b["leeftijd"]
    for i in REVERSED:                                                # sample 1 holds only the reversed copies
        a[f"DKB{i}"] = 6 - a[f"rDKB{i}"]
    covs = ["cov_study", "cov_age", "cov_gender"]
    dkb = [f"DKB{i}" for i in range(1, 36)]
    both = pd.concat([a[["id"] + covs + dkb], b[["id"] + covs + dkb]], ignore_index=True)
    write("scheffers_2017_dbiq", both, {c: c for c in dkb}, [1, 2, 3, 4, 5], covs)
    write("scheffers_2017_rses", b, {f"rses{i}": f"rses{i}" for i in range(1, 11)}, [1, 2, 3, 4], covs[1:])


if __name__ == "__main__":
    main()
