#!/usr/bin/env python3
# Source: https://zenodo.org/records/12200702
# DOI: 10.5281/zenodo.12200702
# Döring, L., Kellendonk, S., & Lemaire, M. (2024). Daten der Data Literacy Bedarfserhebung für die historisch arbeitenden Disziplinen (Erhebungszeitraum: August-Oktober 2023) [Data set]. Zenodo. https://doi.org/10.5281/zenodo.12200702
# Data: data.xlsx
# License: CC BY 4.0 (stated on the deposit)
# Codebook: sheet Codebuch of the data file
# German-speaking historians, from students to teaching staff; the survey asked students, doctoral or other researchers and teaching staff in separate versions of the questions, so each group has its own tables. Agreement runs from 1 to 5 as in the file; 0 (cannot judge) is treated as missing. In the checklists 1 is chosen and 0 not chosen, among people who saw the question. The short agreement blocks on working with data (preparing, evaluating, reusing, storing, ethics, rights) are kept together per group. Free-typed answers are not used.
# Item text: shipped (sheet Codebuch; German, English by IRW)
# PII: none in the file.
# id is the row position in the source file unless stated above; resp is as recorded unless stated above.

import hashlib
import os
import re
import sys
import urllib.request

import pandas as pd

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from irw_validate._checks import run_qc  # noqa: E402

OUT = os.path.join(ROOT, "automated_finding", "irw_output")
CACHE = os.path.join(ROOT, "automated_finding", "runs", "raw_cache", "doring_2024_data_literacy")
FILES = {
    'data.xlsx': ('https://zenodo.org/api/records/12200702/files/2024-06-06-aufbereitete_Daten.xlsx/content',
        '7b142956370fe24fae0e05d3855b07edc9f6bec126a90bc33f1371c9856ff0cf'),
}

GROUPS = {
    "students": (["AK01"], ["DA01", "DE01", "DN01", "DS01", "ET01", "RT01", "SP01"]),
    "phd": (["AK02"], ["DA04", "DE03", "DN03", "DS02", "ET02", "RT03", "SP02"]),
    "teachers": (["AK03"], ["DA05", "DE04", "DN05", "DS03", "ET03", "RT04", "SP03"]),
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
    d = pd.read_excel(raw("data.xlsx"), sheet_name="bearbeiteter DA_1", header=None)
    d.columns = [str(c) for c in d.iloc[0]]
    d = d[pd.to_numeric(d["CASE"], errors="coerce").notna()].reset_index(drop=True)
    d = d.loc[:, ~d.columns.duplicated()].copy()
    print(len(d))
    d["id"] = range(1, len(d) + 1)
    five = [1, 2, 3, 4, 5]
    for g, (know, work) in GROUPS.items():
        for name, stems in (("knowledge", know), ("practice", work)):
            items = [c for c in d.columns if re.match("(" + "|".join(stems) + r")_\d\d(_EA)?$", c)]
            write(f"doring_2024_data_{name}_{g}", d, items, five, [])
    for name, stem in (("metadata_standards", "DA02"), ("preparation_methods", "DA03"), ("analysis_methods", "DE02")):
        items = [c for c in d.columns if re.fullmatch(stem + r"_\d\d", c)]
        for c in items:
            d[c] = pd.to_numeric(d[c], errors="coerce").map({1: 0, 2: 1})
        write("doring_2024_data_" + name, d, items, [0, 1], [])


if __name__ == "__main__":
    main()
