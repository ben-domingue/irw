#!/usr/bin/env python3
# Source: https://doi.org/10.6084/m9.figshare.26335867.v1
# DOI: 10.6084/m9.figshare.26335867.v1
# Hogg, R. (2024). Mental Toughness Project Data & Output [Data set]. figshare. https://doi.org/10.6084/m9.figshare.26335867.v1
# Data: Data_Set.sav
# License: CC BY 4.0 (CC BY 4.0 on the DataCite record)
# Codebook: none
# Adults in Australia, 292 people. Mental Toughness Index, 8 items, 1-7; DASS-21, 0-3; Self-Compassion Scale, 26 items, 1-5; Short Dark Triad, 27 items, 1-5.
# For DASS-21 the file's 0-3 copies are used (the export codes are one higher than the printed labels 0-3).
# 13 self-compassion items and 5 dark triad items are in the file only reverse-coded (REV_); they are turned back to the answer given, 6 - x.
# Dark triad codes are the file's labels: MACH, NARC, PSYC and the position in the subscale.
# Occupation (free text) is left out.
# Item text: not shipped -- item numbers only; needs the published scales.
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
CACHE = os.path.join(ROOT, "automated_finding", "runs", "raw_cache", "hogg_2024_mental_toughness")
FILES = {
    'Data_Set.sav': ('https://ndownloader.figshare.com/files/47797519',
        '53743f5bf54085c68fd2763108e5cee53a4000f839caf4c7bd1cc254ff7e3418'),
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
    d = pd.read_spss(raw("Data_Set.sav"), convert_categoricals=False)
    assert len(d) == 292
    d["id"] = range(1, 293)
    d["cov_gender"] = d["Gender"].map({1: "male", 2: "female", 3: "non-binary"})
    d["cov_age"] = d["Age"]
    covs = ["cov_gender", "cov_age"]
    write("hogg_2024_mental_toughness", d, [f"MT_{i}" for i in range(1, 9)], [1, 2, 3, 4, 5, 6, 7], covs)
    assert all((d[f"NEW_DASS{i}"] == d[f"DASS_{i}"] - 1).all() for i in range(1, 22))
    write("hogg_2024_dass21", d, {f"NEW_DASS{i}": f"DASS_{i}" for i in range(1, 22)}, [0, 1, 2, 3], covs)
    sc = {(f"SC_{i}" if f"SC_{i}" in d.columns else f"REV_SC_{i}"): f"SC_{i}" for i in range(1, 27)}
    write("hogg_2024_self_compassion", d, sc, [1, 2, 3, 4, 5], covs, undo=[v for k, v in sc.items() if k.startswith("REV")], top=6)
    names = [f"{s}_{i}" for s in ("MACH", "NARC", "PSYC") for i in range(1, 10)]
    dt = {(f"DT_{k}" if f"DT_{k}" in d.columns else "REV_" + n): n for k, n in enumerate(names, 1)}
    write("hogg_2024_dark_triad", d, dt, [1, 2, 3, 4, 5], covs, undo=[v for k, v in dt.items() if k.startswith("REV")], top=6)


if __name__ == "__main__":
    main()
