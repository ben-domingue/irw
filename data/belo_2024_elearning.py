#!/usr/bin/env python3
# Source: https://figshare.com/articles/dataset/Raw_Data_-_E-Learning_Platform_in_an_Aviation_Institution/25540963
# DOI: 10.6084/m9.figshare.25540963
# Belo, A. V. M., Prasetyo, Y. T., Roque, R. A. C., Benito, O. P., Cahigas, M. M. L., Gumasing, M. J. J., Borres, R. D., & Nadlifatin, R. (2024). Investigating students’ intention to utilize an e-learning platform in an aviation institution during the COVID-19 pandemic. PLOS ONE, 19(12), e0308180. https://doi.org/10.1371/journal.pone.0308180
# Data: DUMMY-CODED-for-Practicum.csv
# License: CC BY 4.0 (stated on the deposit)
# Codebook: none
# 1 strongly disagree to 5 strongly agree. The file has the answers only.
# Item text: not shipped -- the scales are adapted from published ones, with no grant found; the wording is in Table 1 of the article.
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
CACHE = os.path.join(ROOT, "automated_finding", "runs", "raw_cache", "belo_2024_elearning")
FILES = {
    'DUMMY-CODED-for-Practicum.csv': ('https://ndownloader.figshare.com/files/45451513',
        '42061bc7d69c244fe491f8dccc5ed5479a46073abe0e804fdc3dc4c21cc6a662'),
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
    d = pd.read_csv(raw('DUMMY-CODED-for-Practicum.csv'))
    assert len(d) == 503
    d["id"] = range(1, 504)
    covs = []
    write("belo_2024_elearning_system", d, [f"SQ{i}" for i in range(1, 5)], list(range(1, 6)), covs)
    write("belo_2024_elearning_ease", d, [f"PEU{i}" for i in range(1, 5)], list(range(1, 6)), covs)
    write("belo_2024_elearning_information", d, [f"IQ{i}" for i in range(1, 5)], list(range(1, 6)), covs)
    write("belo_2024_elearning_usefulness", d, [f"PU{i}" for i in range(1, 5)], list(range(1, 6)), covs)
    write("belo_2024_elearning_satisfaction", d, [f"US{i}" for i in range(1, 5)], list(range(1, 6)), covs)
    write("belo_2024_elearning_outcomes", d, [f"LO{i}" for i in range(1, 5)], list(range(1, 6)), covs)
    write("belo_2024_elearning_instructor", d, [f"IC{i}" for i in range(1, 5)], list(range(1, 6)), covs)
    write("belo_2024_elearning_course", d, [f"CD{i}" for i in range(1, 5)], list(range(1, 6)), covs)
    write("belo_2024_elearning_efficacy", d, [f"CSE{i}" for i in range(1, 5)], list(range(1, 6)), covs)
    write("belo_2024_elearning_playfulness", d, [f"PP{i}" for i in range(1, 5)], list(range(1, 6)), covs)
    write("belo_2024_elearning_intention", d, [f"BI{i}" for i in range(1, 5)], list(range(1, 6)), covs)
    write("belo_2024_elearning_attitude", d, [f"ATT{i}" for i in range(1, 5)], list(range(1, 6)), covs)


if __name__ == "__main__":
    main()
