#!/usr/bin/env python3
# Source: https://osf.io/rqm8y/
# DOI: 10.1093/iwc/iwag036
# Paper: Lassila, Aledavood, Kulshrestha & Lindqvist (2026), Interacting with Computers, iwag036.
# Data: iwag036_data_anon.csv
# License: CC BY 4.0
# Codebook: https://osf.io/download/8j5md/
# Technology Overload Scale for web browsers, German, 15 items, 1 (strongly disagree) to 7
# (strongly agree). 1,121 people in up to four survey waves in 2023. IO information, FO system
# feature and CO communication overload.
# IO5 and IO6 are worded in the opposite direction and are as answered. The columns IO1 to IO4
# without a wave prefix are factor scores and are not used.
# Item text: not shipped -- German items and English translations are in iwag036_survey_items.pdf in the deposit; rights to the wording were not checked.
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
CACHE = os.path.join(ROOT, "automated_finding", "runs", "raw_cache", "lassila_2026_technology_overload")
FILES = {
    "iwag036_data_anon.csv": ("https://osf.io/download/bjq26/",
        "1fe0b7da6c718be58d8320fff3e33c281b43f478681fc8f04872ef0ef2a028de"),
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
    d = pd.read_csv(raw("iwag036_data_anon.csv"))
    assert d.shape == (1121, 66), d.shape
    d["id"] = range(1, len(d) + 1)
    codes = [f"IO{i}" for i in range(1, 8)] + [f"FO{i}" for i in range(1, 5)] + [f"CO{i}" for i in range(1, 5)]
    parts = []
    for w in range(1, 5):                                             # columns are W1IO1 ... W4CO4
        x = d[["id"] + [f"W{w}{c}" for c in codes]].copy()
        x.columns = ["id"] + codes
        x["wave"] = w
        parts.append(x)
    write("lassila_2026_technology_overload", pd.concat(parts, ignore_index=True), {c: c for c in codes}, list(range(1, 8)), ["wave"])


if __name__ == "__main__":
    main()
