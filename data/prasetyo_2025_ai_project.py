#!/usr/bin/env python3
# Source: https://zenodo.org/records/17605078
# DOI: 10.5281/zenodo.17605078
# Prasetyo, G. (2025). Raw Data for SmartPLS AI in Project Management [Data set]. Zenodo. https://doi.org/10.5281/zenodo.17605078
# Data: Raw_Data_Agilenesia_x_Populix.xlsx
# License: CC BY 4.0 (stated on the deposit)
# Codebook: none
# Answers run 1 to 6. The column headings name the constructs.
# Item text: not shipped -- the scales are published ones or adapted from them, with no grant found; the file has item codes only.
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
CACHE = os.path.join(ROOT, "automated_finding", "runs", "raw_cache", "prasetyo_2025_ai_project")
FILES = {
    'Raw_Data_Agilenesia_x_Populix.xlsx': ('https://zenodo.org/api/records/17605078/files/Raw%20Data%20Agilenesia%20x%20Populix.xlsx/content',
        '69bfc4c52c9b13d4ca3d437f7210f507decbf37cac066e121c9d62d00b5af890'),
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
    d = pd.read_excel(raw('Raw_Data_Agilenesia_x_Populix.xlsx'))
    d.columns = [str(c).strip().split("-")[-1].strip() for c in d.columns]
    assert len(d) == 222
    d["id"] = range(1, 223)
    covs = []
    write("prasetyo_2025_ai_project_ease", d, [f"PEU{i}" for i in range(1, 4)], list(range(1, 7)), covs)
    write("prasetyo_2025_ai_project_pu", d, [f"PU{i}" for i in range(1, 4)], list(range(1, 7)), covs)
    write("prasetyo_2025_ai_project_bi", d, [f"BI{i}" for i in range(1, 4)], list(range(1, 7)), covs)
    write("prasetyo_2025_ai_project_technical", d, [f"TRAA{i}" for i in range(1, 4)], list(range(1, 7)), covs)
    write("prasetyo_2025_ai_project_non_technical", d, [f"NTRA{i}" for i in range(1, 6)], list(range(1, 7)), covs)
    write("prasetyo_2025_ai_project_success", d, [f"PS{i}" for i in range(1, 4)], list(range(1, 7)), covs)
    write("prasetyo_2025_ai_project_practice", d, [f"PMP{i}" for i in range(1, 4)], list(range(1, 7)), covs)


if __name__ == "__main__":
    main()
