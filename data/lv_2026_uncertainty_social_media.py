#!/usr/bin/env python3
# Source: https://doi.org/10.6084/m9.figshare.35392492
# DOI: 10.6084/m9.figshare.35392492
# Lv, M. (2026). Intolerance of Uncertainty, State Anxiety, and Problematic Digital Engagement During University Transition: A Diary and Longitudinal Study [Data set]. figshare. https://doi.org/10.6084/m9.figshare.35392492
# Data: Study_2.zip
# License: CC BY 4.0 (stated on the DataCite record)
# Codebook: none
# Chinese first-year university students, 787 people measured three times (Study 2 of the deposit); wave is the measurement.
# Intolerance of Uncertainty Scale, 12 items, 1-5; six state anxiety items, 1-4; Bergen Social Media Addiction Scale, 6 items, 1-5.
# A few cells hold one fraction per item and wave, equal to that item's mean (missing answers filled in); they are dropped.
# State anxiety items 1, 4 and 5 (calm, relaxed, content) are stored reversed (they go up with items 2, 3 and 6) and are returned to the answer given.
# Study 1 of the deposit is a diary with two items per construct and is not built.
# Item text: not shipped -- the variable labels carry the Chinese wording, but the IUS and the STAI are blocked and the BSMAS is held in the rights register.
# PII: none in the file.
# id is the row position in the source file unless stated above; resp is as recorded unless stated above.

import hashlib
import os
import sys
import tempfile
import urllib.request
import zipfile

import pandas as pd

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from irw_validate._checks import run_qc  # noqa: E402

OUT = os.path.join(ROOT, "automated_finding", "irw_output")
CACHE = os.path.join(ROOT, "automated_finding", "runs", "raw_cache", "lv_2026_uncertainty_social_media")
FILES = {
    'Study_2.zip': ('https://ndownloader.figshare.com/files/72763945',
        'c124e90c026ef96ea0d3c864bf3643a8cb0c6efbf5c944e33a3a2bbb7b725017'),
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
    with zipfile.ZipFile(raw("Study_2.zip")) as z, tempfile.TemporaryDirectory() as tmp:
        name = [n for n in z.namelist() if n.endswith("study2 raw data.sav")][0]
        path = os.path.join(tmp, "study2.sav")
        with open(path, "wb") as fh:
            fh.write(z.read(name))
        d = pd.read_spss(path, convert_categoricals=False)
    assert len(d) == 787
    d["id"] = range(1, 788)
    waves = []
    for w in (1, 2, 3):
        cols = {f"T{w}{s}{i}": f"{s}{i}" for s, n in (("BSMAS", 6), ("IU", 12), ("SAI", 6)) for i in range(1, n + 1)}
        x = d[["id", "GENDER", "AGE"] + list(cols)].rename(columns=cols)
        x["wave"] = w
        waves.append(x)
    d = pd.concat(waves, ignore_index=True)
    d["cov_gender"] = d["GENDER"].map({0: "female", 1: "male"})
    d["cov_age"] = d["AGE"]
    covs = ["wave", "cov_gender", "cov_age"]
    write("lv_2026_ius12", d, [f"IU{i}" for i in range(1, 13)], [1, 2, 3, 4, 5], covs)
    write("lv_2026_state_anxiety", d, [f"SAI{i}" for i in range(1, 7)], [1, 2, 3, 4], covs, undo=["SAI1", "SAI4", "SAI5"], top=5)
    write("lv_2026_bsmas", d, [f"BSMAS{i}" for i in range(1, 7)], [1, 2, 3, 4, 5], covs)


if __name__ == "__main__":
    main()
