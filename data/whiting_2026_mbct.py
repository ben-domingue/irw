#!/usr/bin/env python3
# Source: https://zenodo.org/records/23227074
# DOI: 10.5281/zenodo.23227074
# Whiting, C., Arroyo, J., & Nook, E. C. (2026). Examining Factors that Influence Acceptability of Mindfulness-Based Cognitive Therapy: Experimental and Correlational Approaches [Data set]. Zenodo. https://doi.org/10.5281/zenodo.23227074
# Data: study1.csv, study2.csv
# License: CC BY 4.0 (stated on the deposit)
# Codebook: README.md of the deposit
# Two online experiments (305 and 705 adults) on how mindfulness-based cognitive therapy is described. Items are used as answered; the copies ending in r are the reversed ones and are not used. The acceptability scale is one table over both studies, with ids running on. In study 2 the religiosity items 3 and 4 keep their longer answer lists (up to 6 and 8), in study 1 they are on 1 to 5, so there are two tables. Concerns about the therapy were rated 0-100 before (wave 1) and after (wave 2) the text by people who had named the concern. Free-typed concerns are not used.
# Item text: not shipped -- the files have item codes only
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
CACHE = os.path.join(ROOT, "automated_finding", "runs", "raw_cache", "whiting_2026_mbct")
FILES = {
    'study1.csv': ('https://zenodo.org/api/records/23227074/files/data_study1.csv/content',
        'cde2cde2e9a50fe2d5804ecc8dd366d14191ed7e7c3a765b523e173205b81364'),
    'study2.csv': ('https://zenodo.org/api/records/23227074/files/data_study2.csv/content',
        'c8c3a686ec3e4b91c38512c584b979e3a318675af0b36c937f8bca10c02e7ccd'),
}


def raw(name):
    """Download once, check the sha256, return the local path."""
    url, sha = FILES[name]
    os.makedirs(CACHE, exist_ok=True)
    path = os.path.join(CACHE, name)
    if not os.path.exists(path):
        req = urllib.request.Request(url, headers={"User-Agent": "irw-pipeline/1.0"})
        with urllib.request.urlopen(req, timeout=1200) as r:
            body = r.read()
        assert hashlib.sha256(body).hexdigest() == sha, name + " changed at the source"
        with open(path, "wb") as fh:
            fh.write(body)
    with open(path, "rb") as fh:
        assert hashlib.sha256(fh.read()).hexdigest() == sha, name + " changed at the source"
    return path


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
    a, b = pd.read_csv(raw("study1.csv")), pd.read_csv(raw("study2.csv"))
    assert (len(a), len(b)) == (305, 705)
    a["id"], b["id"] = range(1, 306), range(306, 306 + 705)
    a["cov_study"], b["cov_study"] = "study 1", "study 2"
    a["cov_condition"] = a["Scientific"].map({1: "scientific", 0: "not scientific"}) + ", " + a["Religious"].map({1: "religious", 0: "not religious"})
    b["cov_condition"] = b["condition"].map({1: "none", 2: "tailored", 3: "comprehensive"})
    a["cov_education"], b["cov_education"] = a["education_label"], b["Education"]
    for x in (a, b):
        x["cov_age"] = x["age"]
        x["cov_sex_at_birth"] = x["sex_birth"].map({1: "male", 2: "female"})
    own = ["cov_condition", "cov_age", "cov_sex_at_birth", "cov_education"]
    items = [f"TAAS_{i}" for i in range(1, 11)]
    keep = ["id", "cov_study"] + own + items
    write("whiting_2026_mbct_acceptability", pd.concat([a[keep], b[keep]], ignore_index=True), items, list(range(1, 8)), ["cov_study"] + own)
    write("whiting_2026_mbct_expectancy", a, [f"EQ_{i}" for i in range(1, 10)], list(range(1, 8)), own)
    write("whiting_2026_mbct_ttt", a, [f"TTT_{i}" for i in range(1, 6)], list(range(1, 8)), own)
    write("whiting_2026_mbct_crs_study1", a, [f"CRS_{i}" for i in range(1, 16) if i != 7], [1, 2, 3, 4, 5], own)
    write("whiting_2026_mbct_crs_study2", b, [f"CRS_{i}" for i in range(1, 16)], list(range(1, 9)), own)
    names = ["time", "mental_energy", "rel", "effective", "meds", "prev_exp", "group", "existing_strat", "reflect"]
    waves = [b[["id"] + own].assign(wave=w, **{n: b[f"{p}_{n}"] for n in names}) for w, p in ((1, "pre"), (2, "post"))]
    write("whiting_2026_mbct_concerns", pd.concat(waves, ignore_index=True), names, list(range(101)), ["wave"] + own)


if __name__ == "__main__":
    main()
