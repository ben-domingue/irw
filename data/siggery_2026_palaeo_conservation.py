#!/usr/bin/env python3
# Source: https://zenodo.org/records/21106021
# DOI: 10.5281/zenodo.21106021
# Siggery, B. (2026). Survey responses for Practitioner Perspectives paper [Data set]. Zenodo. https://doi.org/10.5281/zenodo.21106021
# Data: Supplementary_Materials_2_-_Survey_Responses.xlsx
# License: CC BY 4.0 (stated on the deposit)
# Codebook: none
# 0 = not helpful, 1 = could be helpful, 2 = very helpful. Asked of people with no experience of working with palaeoecological research; the 37 with experience got the same list with other wording ("Based on your experience ...") and are not included. The two ranking blocks and the free text answers are not used.
# Item text: shipped (the second row of the file has the wording).
# PII: none; the column "Status" holds only the words "IP Address". Time stamps and response IDs are not used.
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
CACHE = os.path.join(ROOT, "automated_finding", "runs", "raw_cache", "siggery_2026_palaeo_conservation")
FILES = {
    'Supplementary_Materials_2_-_Survey_Responses.xlsx': ('https://zenodo.org/api/records/21106021/files/Supplementary%20Materials%202%20-%20Survey%20Responses.xlsx/content',
        '89a0e402762106e7a8d8749df015dfd9a2bfbc55c29cad023360efc188793773'),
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
    d = pd.read_excel(raw('Supplementary_Materials_2_-_Survey_Responses.xlsx'))
    d = d.iloc[1:].reset_index(drop=True)
    for i in range(1, 8):
        d[f"Q24_{i}"] = d[f"Q24_{i}"].map({"Not helpful": 0, "Could be helpful": 1, "Very helpful": 2})
    d = d[d["Q24_1"].notna()].reset_index(drop=True)
    assert len(d) == 106
    d["id"] = range(1, 107)
    d["cov_sector"] = d["Q2.2"]
    d["cov_years_in_sector"] = d["Q2.3"]
    d["cov_heard_of_palaeoecology"] = d["Q3.1"]
    covs = ['cov_sector', 'cov_years_in_sector', 'cov_heard_of_palaeoecology']
    write("siggery_2026_palaeo_conservation", d, [f"Q24_{i}" for i in range(1, 8)], list(range(0, 3)), covs)


if __name__ == "__main__":
    main()
