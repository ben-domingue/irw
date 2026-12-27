#!/usr/bin/env python3
# Source: https://doi.org/10.57903/UJ/FSFDHG
# DOI: 10.57903/UJ/FSFDHG
# Kłosowska, J. (2026). Pain thresholds, psychological distress and skin damage in females with Skin Picking Disorder (SPD) symptoms [Data set]. Jagiellonian University Repository (RODBUK). https://doi.org/10.57903/UJ/FSFDHG
# Data: SPD_Dataset.csv
# License: CC0 1.0 (CC0 1.0 on the Jagiellonian University Repository (RODBUK) record)
# Codebook: SPD_Codebook.csv
# Polish women with and without skin picking disorder symptoms, 125 people. DASS-21 (0-3).
# cov_group is the deposit's Group code (0/1).
# Item text: not shipped; the codebook gives item numbers only.
# PII: none in the file; body measurements are left out.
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
CACHE = os.path.join(ROOT, "automated_finding", "runs", "raw_cache", "klosowska_2026_dass21")
FILES = {
    "SPD_Dataset.csv": ("https://uj.rodbuk.pl/api/access/datafile/36571?format=original",
        "0ba265e7886c2b65fb29051028db3dee458458cc3b4565556d6e5f1410abbabe"),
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


def write(table, wide, items, allowed, covs, undo=(), top=None, floor=100):
    """Melt `items` ({source column: item code}) and write one IRW table.

    `undo` lists item codes the deposit had reverse-coded; they are returned to the answer given (top - x).
    """
    items = items if isinstance(items, dict) else {c: c for c in items}
    x = wide[list(items) + covs].rename(columns=items).copy()
    x.insert(0, "id", wide["id"])
    long = x.melt(id_vars=["id"] + covs, value_vars=list(dict.fromkeys(items.values())), var_name="item", value_name="resp")
    long["resp"] = pd.to_numeric(long["resp"], errors="coerce")
    long = long.dropna(subset=["resp"])
    bad = ~long["resp"].isin(allowed)
    if bad.any():
        print(table, "dropped", int(bad.sum()), "cells outside the scale:", sorted(long.loc[bad, "resp"].unique())[:8])
    long = long[~bad]
    long["resp"] = long["resp"].astype(int)
    if undo:
        assert set(undo) <= set(long["item"])
        long["resp"] = long["resp"].where(~long["item"].isin(undo), top - long["resp"])
    key = ["id", "item"] + (["wave"] if "wave" in covs else [])
    long = long[["id", "item", "resp"] + covs].sort_values(key)
    assert not long.duplicated(key).any()
    assert long["id"].nunique() >= floor and long["item"].nunique() == len(set(items.values()))
    fails = [c for c in run_qc(long, permitted_values=allowed) if c.status == "fail"]
    assert not fails, fails
    os.makedirs(OUT, exist_ok=True)
    long.to_csv(os.path.join(OUT, table + ".csv"), index=False)
    print(f"{table}: {long['id'].nunique()} ids, {long['item'].nunique()} items, {len(long)} rows")


def main():
    d = pd.read_csv(raw("SPD_Dataset.csv"), sep=";", encoding="utf-8-sig", decimal=",")
    assert len(d) == 125
    d["id"] = range(1, 126)
    d["cov_group"], d["cov_education"] = d["Group"], d["Education"]
    write("klosowska_2026_dass21", d, [f"DASS_21_{i}" for i in range(1, 22)], [0, 1, 2, 3], ["cov_group", "cov_education"])


if __name__ == "__main__":
    main()
