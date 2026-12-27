#!/usr/bin/env python3
# Source: https://doi.org/10.5281/zenodo.14904164
# DOI: 10.5281/zenodo.14904164
# Korcz, N., Kamińska, A., & Ciesielski, M. (2024). Is the Level of Quality of Life Related to the Frequency of Visits to Natural Areas?. Forests, 15(12), 2257. https://doi.org/10.3390/f15122257
# Data: forests.xlsx
# License: CC BY 4.0 (stated on the deposit)
# Codebook: https://zenodo.org/api/records/14904164/files/zenodo_Forests.xlsx/content
# Residents of the Warsaw area, 1,000 people. How often they spend time in green areas (square, park) and in forests, in summer and in winter, 4 items.
# resp: 0 never, 1 weekends only, 2 1-2 times a week, 3 3-4 times a week, 4 5-6 times a week, 5 every day. The file has the answers as text; the order is ours:
# 'weekends only' is put below '1-2 times a week' because people who chose it visit less often by the other three questions.
# Left out: A1_A to A4_A (the same answers with two categories merged) and the single questions about home and surroundings.
# Item text: shipped (sheet Question code, in English).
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
CACHE = os.path.join(ROOT, "automated_finding", "runs", "raw_cache", "korcz_2024_green_visits")
FILES = {
    'forests.xlsx': ('https://zenodo.org/api/records/14904164/files/zenodo_Forests.xlsx/content',
        '4867c66b27a099fa03bf7c8dbb60e47a06ec5d47157a7809ddab87b4984dba1e'),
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
    d = pd.read_excel(raw("forests.xlsx"), sheet_name="Basic data")
    assert len(d) == 1000
    order = ["never", "weekends only", "1-2 times a week", "3-4 times a week", "5-6 times a week", "every day"]
    items = ["A1", "A2", "A3", "A4"]
    d[items] = d[items].apply(lambda c: c.str.strip().map({v: i for i, v in enumerate(order)}))
    assert d[items].notna().all().all()
    d["id"] = range(1, 1001)
    d["cov_gender"] = d["Q1"].str.strip().map({"F": "female", "M": "male"})
    d["cov_age_group"] = d["Q2"].str.strip()
    d["cov_education"] = d["Q3"].str.strip()
    write("korcz_2024_green_visits", d, items, range(6), ["cov_gender", "cov_age_group", "cov_education"])


if __name__ == "__main__":
    main()
