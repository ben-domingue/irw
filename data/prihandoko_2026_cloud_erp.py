#!/usr/bin/env python3
# Source: https://zenodo.org/records/20502037
# DOI: 10.5281/zenodo.20502037
# Prihandoko, D. (2026). Cloud ERP Adoption in Indonesian MSMEs: Integrating TOE–DOI with PLS-SEM and Neural Networks [Data set]. Zenodo. https://doi.org/10.5281/zenodo.20502037
# Data: Data_Responden_392_Sudah_Clear_Data.csv
# License: CC BY 4.0 (stated on the deposit)
# Codebook: none
# Answers run 1 to 5. Organizational culture has two items only. The description names the constructs.
# 1 later row that repeats the whole of an earlier row is dropped.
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
CACHE = os.path.join(ROOT, "automated_finding", "runs", "raw_cache", "prihandoko_2026_cloud_erp")
FILES = {
    'Data_Responden_392_Sudah_Clear_Data.csv': ('https://zenodo.org/api/records/20502037/files/Data%20Responden%20392%20Sudah%20Clear%20Data.csv/content',
        '7bb07df46556422d57fe1e5e8ba817aad7ee8527189ad6ef3d1840d9db0f866c'),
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
    d = pd.read_csv(raw('Data_Responden_392_Sudah_Clear_Data.csv'))
    assert len(d) == 391
    items = sorted(set([f"IS{i}" for i in range(1, 4)]) | set([f"RE{i}" for i in range(1, 4)]) | set([f"RA{i}" for i in range(1, 5)]) | set([f"CO{i}" for i in range(1, 5)]) | set([f"IA{i}" for i in range(1, 4)]))
    d = d[~(d.duplicated() & (d[items].nunique(axis=1) >= 3))].reset_index(drop=True)
    assert len(d) == 390
    d["id"] = range(1, 391)
    covs = []
    write("prihandoko_2026_cloud_erp_ict_skills", d, [f"IS{i}" for i in range(1, 4)], list(range(1, 6)), covs)
    write("prihandoko_2026_cloud_erp_regulation", d, [f"RE{i}" for i in range(1, 4)], list(range(1, 6)), covs)
    write("prihandoko_2026_cloud_erp_advantage", d, [f"RA{i}" for i in range(1, 5)], list(range(1, 6)), covs)
    write("prihandoko_2026_cloud_erp_complexity", d, [f"CO{i}" for i in range(1, 5)], list(range(1, 6)), covs)
    write("prihandoko_2026_cloud_erp_intention", d, [f"IA{i}" for i in range(1, 4)], list(range(1, 6)), covs)


if __name__ == "__main__":
    main()
