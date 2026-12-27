#!/usr/bin/env python3
# Source: https://zenodo.org/records/17166269
# DOI: 10.5281/zenodo.17166269
# Valencia-Arias, A., Vélez Holguín, R. M., Gómez Molina, S., & Rendón Urrea, D. L. (2025). Collaboration between digital teams and its influence on the intention to participate in online projects [Data set]. Zenodo. https://doi.org/10.5281/zenodo.17166269
# Data: PLS.xlsx
# License: CC BY 4.0 (stated on the deposit)
# Codebook: none
# 557 people in Colombia answered 15 items on working in digital teams. Only attitude (AT, 3 items) and performance expectancy (PE, 4 items) have three items or more; the other four constructs have two each. The second file of the deposit has background questions, but nothing shows that its rows are in the same order, so no covariates.
# Item text: not shipped -- the deposit has item codes only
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
CACHE = os.path.join(ROOT, "automated_finding", "runs", "raw_cache", "valenciaarias_2025_digital_teams")
FILES = {
    'PLS.xlsx': ('https://zenodo.org/api/records/17166269/files/Colaboraci%C3%B3n%20digital%20-%20PLS.xlsx/content',
        '0675fea0a5f917dca1cd1fb4d0ee9540851fc7577dd1c3bfe4e6136032a325f5'),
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
    d = pd.read_excel(raw("PLS.xlsx"))
    assert len(d) == 557
    d["id"] = range(1, len(d) + 1)
    write("valenciaarias_2025_digital_teams_at", d, ["AT1", "AT2", "AT3"], list(range(1, 6)), [])
    write("valenciaarias_2025_digital_teams_pe", d, ["PE1", "PE2", "PE3", "PE4"], list(range(1, 6)), [])


if __name__ == "__main__":
    main()
