#!/usr/bin/env python3
# Source: https://zenodo.org/records/18659952
# DOI: 10.5281/zenodo.18659952
# Siggery, B. (2026). Survey Responses for Palaeo-Data visualisation paper [Data set]. Zenodo. https://doi.org/10.5281/zenodo.18659952
# Data: Supplementary_Material_3_-_survey_responses.xlsx
# License: CC BY 4.0 (stated on the deposit)
# Codebook: none
# 0 = not an issue, 1 = minor issue, 2 = major issue. The file has the wording as column headings; the item codes are ours, one word per problem in the order of the file. 33 of the 165 people stopped before these questions. Region is kept at the level of the continent; the free text answers are not used.
# Item text: shipped (the column headings are the statements).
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
CACHE = os.path.join(ROOT, "automated_finding", "runs", "raw_cache", "siggery_2026_palaeo_figures")
FILES = {
    'Supplementary_Material_3_-_survey_responses.xlsx': ('https://zenodo.org/api/records/18659952/files/Supplementary%20Material%203%20-%20survey%20responses.xlsx/content',
        '8e0c5937def4bf266207caa57d86599ace6ce74d2cb419b311b0f4ac1cbf38a9'),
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
    d = pd.read_excel(raw('Supplementary_Material_3_-_survey_responses.xlsx'))
    items = ["busy", "attention", "colour", "captions", "depth_scale", "axis_order", "context", "subplots", "metrics", "jargon"]
    d.columns = [items[i - 11] if 11 <= i <= 20 else str(c) for i, c in enumerate(d.columns)]
    for c in items:
        d[c] = d[c].map({"Not an issue": 0, "Minor issue": 1, "Major issue": 2})
    d = d[d[items].notna().any(axis=1)].reset_index(drop=True)
    assert len(d) == 132
    d["id"] = range(1, 133)
    d["cov_career_stage"] = d.iloc[:, 3]
    d["cov_continent"] = d.iloc[:, 6].str.strip()
    covs = ['cov_career_stage', 'cov_continent']
    write("siggery_2026_palaeo_figures", d, ["busy", "attention", "colour", "captions", "depth_scale", "axis_order", "context", "subplots", "metrics", "jargon"], list(range(0, 3)), covs)


if __name__ == "__main__":
    main()
