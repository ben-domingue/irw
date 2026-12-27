#!/usr/bin/env python3
# Source: https://figshare.com/articles/dataset/Study_1_Data_Seeing_Red/1464978
# DOI: 10.6084/m9.figshare.1464978
# Huber, M., Van Boven, L., Park, B., & Pizzi, W. T. (2015). Seeing Red: Anger Increases How Much Republican Identification Predicts Partisan Attitudes and Perceived Polarization. PLOS ONE, 10(9), e0139193. https://doi.org/10.1371/journal.pone.0139193
# Data: Study1DataSeeingRed2015.csv
# License: CC BY 4.0 (stated on the deposit)
# Codebook: none
# Study 1. 1 strongly disagree to 7 strongly agree. cov_emotion is the emotion people were led to feel. The first row of the file holds the wording.
# Item text: shipped (the first row of the file has the full wording of each question).
# PII: none in the file.
# id is the row position in the source file unless stated above; resp is as recorded unless stated above.

import hashlib
import os
import sys
import urllib.request

import pandas as pd

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from irw_validate._checks import run_qc  # noqa: E402

OUT = os.path.join(ROOT, "automated_finding", "irw_output")
CACHE = os.path.join(ROOT, "automated_finding", "runs", "raw_cache", "huber_2015_katrina")
FILES = {
    'Study1DataSeeingRed2015.csv': ('https://ndownloader.figshare.com/files/2150592',
        'ed799be7b8122899cf98a79efc5948316a86165235578e14da2d6da9dcb81c9b'),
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
    d = pd.read_csv(raw('Study1DataSeeingRed2015.csv'))
    d = d.iloc[1:].reset_index(drop=True).apply(pd.to_numeric, errors="coerce")
    assert len(d) == 115
    d["id"] = range(1, 116)
    d["cov_age"] = d["age"]
    d["cov_gender"] = d["gen"].map({1: "female", 2: "male"})
    d["cov_emotion"] = d["emot"].map({1: "anger", -1: "sadness"})
    d["cov_democrat"] = d["dem"]
    d["cov_republican"] = d["rep"]
    covs = ['cov_age', 'cov_gender', 'cov_emotion', 'cov_democrat', 'cov_republican']
    write("huber_2015_katrina_own", d, [f"q1{i}" for i in range(1, 7)], list(range(1, 8)), covs)
    write("huber_2015_katrina_democrat", d, [f"qudem{i}" for i in range(1, 7)], list(range(1, 8)), covs)
    write("huber_2015_katrina_republican", d, [f"qurep{i}" for i in range(1, 7)], list(range(1, 8)), covs)


if __name__ == "__main__":
    main()
