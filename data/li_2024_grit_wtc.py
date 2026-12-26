#!/usr/bin/env python3
# Source: https://doi.org/10.3389/fpsyg.2024.1468464
# DOI: 10.3389/fpsyg.2024.1468464.s001
# Li, G. (2024). The effect of grit on L2 willingness to communicate among Chinese junior high school students: an analysis of the differential roles of foreign language enjoyment and anxiety. Frontiers in Psychology, 15. https://doi.org/10.3389/fpsyg.2024.1468464
# Data: icate_among_Chinese_junior_high_school_students_an_analysis_of_the_differential_roles_of_foreig.XLSX
# License: CC BY 4.0 (stated on the deposit)
# Codebook: none
# 238 Chinese junior high school students learning English. All items 1-5. Blocks follow the file's own total columns:
# A1-A6 perseverance of effort and B7-B10 consistency of interest (L2 grit), C11-C21 foreign language enjoyment,
# D22-D29 foreign language anxiety, E30-E39 willingness to communicate. Totals are left out.
# cov_repeated_row marks later rows that repeat an earlier row's answers to all items of the tables below.
# Item text: not shipped -- item numbers only; needs the article's instruments.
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
CACHE = os.path.join(ROOT, "automated_finding", "runs", "raw_cache", "li_2024_grit_wtc")
FILES = {
    'icate_among_Chinese_junior_high_school_students_an_analysis_of_the_differential_roles_of_foreig.XLSX': ('https://ndownloader.figshare.com/files/49739616',
        '44537abe4b287fd88f400995a2bc0ebe57e266e2f1d2c6ccde1815609f89a059'),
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
    d = pd.read_excel(raw('icate_among_Chinese_junior_high_school_students_an_analysis_of_the_differential_roles_of_foreig.XLSX'))
    d.columns = ["".join(str(c).split()) for c in d.columns]
    assert len(d) == 238
    d["id"] = range(1, 239)
    d["cov_gender_code"] = d["性别"]
    d["cov_age"] = d["年龄"]
    d["cov_years_english"] = d["英语学习年限"]
    sets = {"grit": [f"A{i}" for i in range(1, 7)] + [f"B{i}" for i in range(7, 11)], "fle": [f"C{i}" for i in range(11, 22)],
            "fla": [f"D{i}" for i in range(22, 30)], "wtc": [f"E{i}" for i in range(30, 40)]}
    ALL = [c for cols in sets.values() for c in cols]
    d["cov_repeated_row"] = repeated(d, ALL)
    for name, cols in sets.items():
        write(f"li_2024_{name}", d, cols, [1, 2, 3, 4, 5], ["cov_gender_code", "cov_age", "cov_years_english", "cov_repeated_row"])


if __name__ == "__main__":
    main()
