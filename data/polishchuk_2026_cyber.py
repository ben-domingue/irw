#!/usr/bin/env python3
# Source: https://zenodo.org/records/19692560
# DOI: 10.5281/zenodo.19692560
# Polishchuk, V., & Sehlianyk, V. (2026). Data from 315 respondents to assess the level of cognitive and operational readiness of citizens of the region to ensure their own digital security (Ukraine) [Data set]. Zenodo. https://doi.org/10.5281/zenodo.19692560
# Data: data.xlsx
# License: CC BY 4.0 (stated on the deposit)
# Codebook: sheet Legend of the data file
# 315 residents of the Transcarpathian region of Ukraine: seven self-ratings of awareness (1-10) and 17 questions on safe behaviour scored 1 (right) or 0 by the authors. The totals and fuzzy values are not used.
# Item text: not shipped -- the sheet Legend describes each question but does not give its wording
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
CACHE = os.path.join(ROOT, "automated_finding", "runs", "raw_cache", "polishchuk_2026_cyber")
FILES = {
    'data.xlsx': ('https://zenodo.org/api/records/19692560/files/Cyber%20Readiness%20Assessment_2%20article.xlsx/content',
        'bbf12e6993167f2deee233406ca90c346a34f2d44740a1d0321050d3dfd9598a'),
}


def raw(name):
    """Download once, check the sha256, return the local path."""
    url, sha = FILES[name]
    os.makedirs(CACHE, exist_ok=True)
    path = os.path.join(CACHE, name)
    if not os.path.exists(path):
        req = urllib.request.Request(url, headers={"User-Agent": "irw-pipeline/1.0"})
        with urllib.request.urlopen(req, timeout=1200) as r:
            body = r.read()
        assert hashlib.sha256(body).hexdigest() == sha, name + " changed at the source"
        with open(path, "wb") as fh:
            fh.write(body)
    with open(path, "rb") as fh:
        assert hashlib.sha256(fh.read()).hexdigest() == sha, name + " changed at the source"
    return path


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
    d = pd.read_excel(raw("data.xlsx"), sheet_name="Input data")
    d = d[d["C"].notna()].reset_index(drop=True)
    assert len(d) == 315
    d["id"] = range(1, 316)
    write("polishchuk_2026_cyber_awareness", d, [f"Kc{i}" for i in range(1, 8)], list(range(1, 11)), [])
    write("polishchuk_2026_cyber_literacy", d, [f"KA{i}" for i in range(1, 18)], [0, 1], [])


if __name__ == "__main__":
    main()
