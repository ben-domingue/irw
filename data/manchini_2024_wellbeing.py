#!/usr/bin/env python3
# Source: https://doi.org/10.60895/REDATA/C8AEZV
# DOI: 10.60895/REDATA/C8AEZV
# Manchini, N., & Trías, D. (2024). Bienestar subjetivo de estudiantes y docentes de Uruguay [Data set]. REDATA. https://doi.org/10.60895/REDATA/C8AEZV
# Data: Docentes.csv; EMS.csv; EBI.csv
# License: CC BY 4.0 (CC BY 4.0 on the REDATA record)
# Codebook: Diccionario.csv
# Teachers (350), upper-secondary students (375) and lower-secondary students (357) in Uruguay. Positive and negative affect (10 items, 1-5) and Satisfaction With Life Scale (5, 1-7).
# id is the group followed by the row position. Eleven rows that repeat an earlier row in every column are left out. The AN items ask how often each negative feeling occurs, as recorded.
# Item text: not shipped; the dictionary gives one word or a number for each item.
# PII: the open answer on emotions is left out.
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
CACHE = os.path.join(ROOT, "automated_finding", "runs", "raw_cache", "manchini_2024_wellbeing")
FILES = {
    "Docentes.csv": ("https://redata.anii.org.uy/api/access/datafile/1835?format=original",
        "feaf5d99e2d9599a0c94007a6a5d12391c923a72f9712b44476b38be308538fc"),
    "EMS.csv": ("https://redata.anii.org.uy/api/access/datafile/1833?format=original",
        "ad73ce28b2d13514d9d4b36bc07d70e0440c5cde8df6de5ed79aaec18290c86a"),
    "EBI.csv": ("https://redata.anii.org.uy/api/access/datafile/1836?format=original",
        "8c21bba6872247ff1c9b501cef39fc675450f87789b0733d0e91bdf7a83036eb"),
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
    parts = []
    for f, n in (("Docentes.csv", 350), ("EMS.csv", 375), ("EBI.csv", 357)):
        x = pd.read_csv(raw(f), sep=None, engine="python", encoding="utf-8-sig")
        assert len(x) == n
        x = x[~x.duplicated()].copy()
        g = f[:-4]
        x["id"] = [f"{g}_{i}" for i in x.index + 1]
        x["cov_group"], x["cov_gender"] = g, x["Género"]
        parts.append(x)
    d = pd.concat(parts, ignore_index=True)
    affect = [f"AP{i}" for i in (1, 4, 7, 8, 10)] + [f"AN{i}" for i in (1, 3, 4, 8, 10)]
    write("manchini_2024_affect", d, affect, [1, 2, 3, 4, 5], ["cov_group", "cov_gender"])
    write("manchini_2024_swls", d, [f"SWLS{i}" for i in range(1, 6)], [1, 2, 3, 4, 5, 6, 7], ["cov_group", "cov_gender"])


if __name__ == "__main__":
    main()
