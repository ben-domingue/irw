#!/usr/bin/env python3
# Source: https://zenodo.org/records/14583499
# DOI: 10.5281/zenodo.14583499
# Berrocal Villegas, S. M. (2024). DATOS DE LA INVESTIGACIÓN SOBRE ESCALA DE CULTURA INVESTIGATIVA [Data set]. Zenodo. https://doi.org/10.5281/zenodo.14583499
# Data: DATA_CULTURA_INVESTIGATIVA.xlsx
# License: CC BY 4.0 (stated on the deposit)
# Codebook: none
# University members in Peru, 288 people. Research culture scale, 33 items, resp 1-5 as in the file (written with a decimal comma).
# Item codes are the item numbers of the file. Gender and level are coded 1/2 without a key and are left out, as is the university.
# Item text: not shipped -- numbers only; the deposit has no questionnaire.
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
CACHE = os.path.join(ROOT, "automated_finding", "runs", "raw_cache", "berrocalvillegas_2024_research_culture")
FILES = {
    'DATA_CULTURA_INVESTIGATIVA.xlsx': ('https://zenodo.org/api/records/14583499/files/DATA%20CULTURA%20INVESTIGATIVA.xlsx/content',
        '70c8de38899c70246a68c7007b76a7f4afea1489c4f06d1e295d2e0477b2122c'),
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
    d = pd.read_excel(raw('DATA_CULTURA_INVESTIGATIVA.xlsx'), header=None, dtype=str)
    h = d.index[d[0] == "Gen"][0]
    assert [str(int(float(v))) for v in d.loc[h, 4:36]] == [str(i) for i in range(1, 34)]
    d = d.loc[h + 1:].dropna(subset=[4]).copy()
    assert len(d) == 288
    d["id"] = range(1, 289)
    for c in range(4, 37):
        d[c] = d[c].str.replace(",", ".")
    write("berrocalvillegas_2024_research_culture", d, {c: f"i{c - 3}" for c in range(4, 37)}, [1, 2, 3, 4, 5], [])


if __name__ == "__main__":
    main()
