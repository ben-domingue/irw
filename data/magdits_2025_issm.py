#!/usr/bin/env python3
# Source: https://zenodo.org/records/14963701
# DOI: 10.5281/zenodo.14963701
# Magdits, A. (2025). Research Data for SmartPLS Model MMB and DL-ML ISSM [Data set]. Zenodo. https://doi.org/10.5281/zenodo.14963701
# Data: Input_PLS_4_374_x_75_MMB_ISSM.xlsx
# License: CC BY 4.0 (stated on the deposit)
# Codebook: none
# DeLone and McLean information systems success model with middle manager behavior, answers 1 to 5. The same author deposited an earlier file of 369 rows (10.5281/zenodo.14997118), 358 of them the same as here; it is not used.
# Item codes and construct names follow the code prefixes of the file and the title of the study.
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
CACHE = os.path.join(ROOT, "automated_finding", "runs", "raw_cache", "magdits_2025_issm")
FILES = {
    'Input_PLS_4_374_x_75_MMB_ISSM.xlsx': ('https://zenodo.org/api/records/14963701/files/Input%20PLS%204%20374%20x%2075%20MMB%20ISSM.xlsx/content',
        '6fa61be071c36735316f5742d16ee5208c8cf575eb1547e9fe15b54bbea561ff'),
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
    d = pd.read_excel(raw('Input_PLS_4_374_x_75_MMB_ISSM.xlsx'))
    assert len(d) == 374
    d["id"] = range(1, 375)
    covs = []
    write("magdits_2025_issm_information_quality", d, [f"IQ-{i:02d}" for i in range(1, 10)], list(range(1, 6)), covs)
    write("magdits_2025_issm_system_quality", d, [f"ISQ-{i:02d}" for i in range(1, 10)], list(range(1, 6)), covs)
    write("magdits_2025_issm_service_quality", d, [f"SQ-{i:02d}" for i in range(1, 10)], list(range(1, 6)), covs)
    write("magdits_2025_issm_use", d, [f"ISU-{i:02d}" for i in range(1, 10)], list(range(1, 6)), covs)
    write("magdits_2025_issm_manager", d, [f"MMB-{i:02d}" for i in range(1, 26)], list(range(1, 6)), covs)
    write("magdits_2025_issm_net_results", d, [f"NR-{i:02d}" for i in range(1, 15)], list(range(1, 6)), covs)


if __name__ == "__main__":
    main()
