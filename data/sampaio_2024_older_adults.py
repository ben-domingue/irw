#!/usr/bin/env python3
# Source: https://doi.org/10.6084/m9.figshare.25746663.v2
# DOI: 10.6084/m9.figshare.25746663.v2
# Sampaio, A. (2024). Qualidade de vida de pessoas idosas na Amazônia Ocidental / Quality of life of older adults in the Western Amazon [Data set]. figshare. https://doi.org/10.6084/m9.figshare.25746663.v2
# Data: Database_Quality_of_life_of_older_adults_in_the_Western_Amazon.xlsx
# License: CC BY 4.0 (CC BY 4.0 on the figshare record)
# Codebook: none
# Older adults using basic health units in the Western Amazon, Brazil, 423 people. WHOQOL-BREF (26 items, 1-5), WHOQOL-OLD (24 items, 1-5), basic activities of daily living (6 items, 0/1) and instrumental activities (7 items, 1-3).
# Items are as answered: WHOQOL-BREF Q3, Q4 and Q26 run opposite to the rest. Single stray codes 0, 7 and 9 are dropped.
# Four blocks of 12 yes/no items (SE, SBP, O, C) are left out: the deposit does not say what they are. Health unit is left out.
# Item codes: Q1-Q26 and Old1-Old24 are the column names; adl1-6 and iadl1-7 follow the file order of the activity columns.
# Item text: not shipped -- the activity columns carry English translations of short stems from a published index; the WHOQOL terms bar reproduction.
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
CACHE = os.path.join(ROOT, "automated_finding", "runs", "raw_cache", "sampaio_2024_older_adults")
FILES = {
    'Database_Quality_of_life_of_older_adults_in_the_Western_Amazon.xlsx': ('https://ndownloader.figshare.com/files/47776249',
        '6302bc374433c58dfa0d29bd86f1dd30f6d7d5cad1117bb4b5d4384f0f35eb0c'),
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
    d = pd.read_excel(raw('Database_Quality_of_life_of_older_adults_in_the_Western_Amazon.xlsx'))
    assert len(d) == 423 and d["Identification"].is_unique
    d["id"] = d["Identification"]
    d["cov_age"] = d["Age"]
    covs = ["cov_age"]
    write("sampaio_2024_whoqol_bref", d, [f"Q{i}" for i in range(1, 27)], [1, 2, 3, 4, 5], covs)
    write("sampaio_2024_whoqol_old", d, [f"Old{i}" for i in range(1, 25)], [1, 2, 3, 4, 5], covs)
    a = list(d.loc[:, "Bathes without assistance?":"Feeds without assistance?"].columns)
    b = list(d.loc[:, "1. Is able to use the telephone":"7. Is able to manage finances"].columns)
    assert len(a) == 6 and len(b) == 7
    write("sampaio_2024_adl", d, {c: f"adl{i}" for i, c in enumerate(a, 1)}, [0, 1], covs)
    write("sampaio_2024_iadl", d, {c: f"iadl{i}" for i, c in enumerate(b, 1)}, [1, 2, 3], covs)


if __name__ == "__main__":
    main()
