#!/usr/bin/env python3
# Source: https://journals.plos.org/plosone/article?id=10.1371/journal.pone.0183633
# DOI: 10.1371/journal.pone.0183633 (paper); 10.5061/dryad.s07g6 (data)
# Paper: Hou, Ndasauka, Jiang, Ye, Wang, Yang, Li, Zhang, Pang, Kong, Xu & Zhang (2017), PLOS ONE 12(8), e0183633.
# Data: WeChat Data CFA.sav (Dryad asks for a browser download; put the file in CACHE under the name in FILES)
# License: CC0 1.0 (Dryad record)
# Codebook: none
# College students in China, the paper's second sample, 745 people.
#   wechat_use           15 items kept from a 24-item pool (Item1 to Item24, pool numbers), WeChat Excessive Use Scale, 1-5
#   mobile_phone_use     MPPU1-13 and MPPUS14-27, Mobile Phone Problem Use Scale, 1-10
#   locus_of_control     LOC1-24, 1-6
#   social_support       SSS1-12, 1-4
#   social_interaction   SIS1-24, 0-4
#   personality          QTP1-60, five-factor inventory, 0-4
#   loneliness           LON1-20, 1-4
#   microblog_use        MEUS1-10, 1-6
# Missing answers were filled with the item mean in the deposit (one non-integer value per item); those cells are dropped.
# In social_support, loneliness and personality some items were reverse-coded after that filling, which left the filled value
#   in the original direction: it equals (lowest + highest - item mean) for exactly those items. They are returned to the
#   answer given. LON10 has no filled cell; it is treated as reverse-coded because it correlates positively with the nine other
#   positively worded items after their recode, and the scale's standard key lists it.
# The first sample's file (N=500, the 24-item pool) is not used, because it records each respondent's year and month of birth.
# Item text: not shipped -- no labels in the file; the WeChat items are in the paper's Table 1, published as an image.
# PII: none in the file.
# id is the row position in the source file unless stated above; resp is as recorded unless stated above.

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
CACHE = os.path.join(ROOT, "automated_finding", "runs", "raw_cache", "hou_2017_wechat_use")
FILES = {
    "WeChat_Data_CFA.sav": ("https://datadryad.org/api/v2/files/33008/download",
        "e7e4d71b511e976dd6b417fc1fae770b460c2e4344f25eb984fc53ad334f053a"),
}


def raw(name):
    """Download once, check the sha256, return the local path."""
    url, sha = FILES[name]
    os.makedirs(CACHE, exist_ok=True)
    path = os.path.join(CACHE, name)
    if not os.path.exists(path):
        req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 (research data)"})
        with urllib.request.urlopen(req, timeout=300) as r:
            body = r.read()
        assert hashlib.sha256(body).hexdigest() == sha, name + " changed at the source"
        with open(path, "wb") as fh:
            fh.write(body)
    with open(path, "rb") as fh:
        assert hashlib.sha256(fh.read()).hexdigest() == sha, name + " changed at the source"
    return path


def repeated(d, cols):
    """1 for a later row that repeats an earlier row's answers to all of `cols` (3 or more distinct values)."""
    x = d[cols].apply(pd.to_numeric, errors="coerce")
    return (x.duplicated() & (x.nunique(axis=1) >= 3) & (x.notna().sum(axis=1) >= 20)).astype(int)


def write(table, wide, items, allowed, covs, undo=(), top=None):
    """Melt `items` ({source column: item code}) and write one IRW table.

    `undo` lists item codes the deposit had reverse-coded; they are returned to the answer given (top - x).
    """
    items = items if isinstance(items, dict) else {c: c for c in items}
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
    if undo:
        assert set(undo) <= set(long["item"])
        long["resp"] = long["resp"].where(~long["item"].isin(undo), top - long["resp"])
    long = long[["id", "item", "resp"] + covs].sort_values(["id", "item"] + (["wave"] if "wave" in covs else []))
    assert not long.duplicated(["id", "item"] + (["wave"] if "wave" in covs else [])).any()
    assert long["id"].nunique() >= 100 and long["item"].nunique() == len(items)
    fails = [c for c in run_qc(long, permitted_values=allowed) if c.status == "fail"]
    assert not fails, fails
    os.makedirs(OUT, exist_ok=True)
    long.to_csv(os.path.join(OUT, table + ".csv"), index=False)
    print(f"{table}: {long['id'].nunique()} ids, {long['item'].nunique()} items, {len(long)} rows")


def main():
    d, _ = pyreadstat.read_sav(raw("WeChat_Data_CFA.sav"))
    assert len(d) == 745, d.shape
    d["id"] = range(1, len(d) + 1)
    d["cov_age"] = d["Age"].where(d["Age"] % 1 == 0).astype("Int64")
    undo = {"SSS": [1, 2, 7, 8, 11, 12], "LON": [1, 4, 5, 6, 9, 10, 15, 16, 19, 20],
            "QTP": [1, 8, 14, 15, 16, 18, 23, 24, 30, 31, 39, 42, 45, 46, 48, 55, 57, 59]}
    for p, k, top in (("SSS", 12, 5), ("LON", 20, 5), ("QTP", 60, 4)):   # check the evidence the note above describes
        for i in range(1, k + 1):
            x = d[f"{p}{i}"].dropna()
            filled = x[x % 1 != 0].unique()
            assert len(filled) <= 1
            if len(filled):
                m = x[x % 1 == 0].mean()
                assert (abs(top - m - filled[0]) < abs(m - filled[0])) == (i in undo[p]), (p, i)
            else:
                assert (p, i) == ("LON", 10)
    blocks = [("wechat_use", [c for c in d.columns if c.startswith("Item") and c[4:].isdigit()], range(1, 6), None, None),
              ("mobile_phone_use", [c for c in d.columns if c.startswith("MPPU") and c.strip("MPUS").isdigit()], range(1, 11), None, None),
              ("locus_of_control", [f"LOC{i}" for i in range(1, 25)], range(1, 7), None, None),
              ("social_support", [f"SSS{i}" for i in range(1, 13)], range(1, 5), "SSS", 5),
              ("social_interaction", [f"SIS{i}" for i in range(1, 25)], range(0, 5), None, None),
              ("personality", [f"QTP{i}" for i in range(1, 61)], range(0, 5), "QTP", 4),
              ("loneliness", [f"LON{i}" for i in range(1, 21)], range(1, 5), "LON", 5),
              ("microblog_use", [f"MEUS{i}" for i in range(1, 11)], range(1, 7), None, None)]
    assert len(blocks[0][1]) == 15 and len(blocks[1][1]) == 27
    covs = ["cov_age"]
    d["cov_repeated_row"] = repeated(d, [c for b in blocks for c in b[1]])
    if d["cov_repeated_row"].any():
        print("repeated rows", int(d["cov_repeated_row"].sum()))
        covs.append("cov_repeated_row")
    for table, cols, allowed, key, top in blocks:
        write("hou_2017_" + table, d, cols, list(allowed), covs, [f"{key}{i}" for i in undo[key]] if key else (), top)


if __name__ == "__main__":
    main()
