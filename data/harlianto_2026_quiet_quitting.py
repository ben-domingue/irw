#!/usr/bin/env python3
# Source: https://zenodo.org/records/20205335
# DOI: 10.5281/zenodo.20205335
# Harlianto, J., Farhan, M., & Christ, L. C. (2026). Quiet Quitting, Work Engagement, and Employee Productivity [Data set]. Zenodo. https://doi.org/10.5281/zenodo.20205335
# Data: Data_QQ_WE_EP_Zenodo.xlsx
# License: CC BY 4.0 (stated on the deposit)
# Codebook: none
# 336 employees aged 15 to 28 in Jakarta. Quiet quitting (QQ, 9 items), work engagement (WEV, WED, WEA, 17), productivity (PIE, PEO, 7), all 1-5.
# The first data row holds the full statements.
# cov_repeated_row marks later rows that repeat an earlier row's answers to all items of the tables below.
# Item text: not shipped -- the Indonesian wording is in the file; work engagement follows the UWES (blocked) and the source of the other two was not found.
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
CACHE = os.path.join(ROOT, "automated_finding", "runs", "raw_cache", "harlianto_2026_quiet_quitting")
FILES = {
    'Data_QQ_WE_EP_Zenodo.xlsx': ('https://zenodo.org/api/records/20205335/files/Data%20QQ%20WE%20EP_Zenodo.xlsx/content',
        'dac508b7acf5471984ab31bac17406a56ef68391ea4d639dff909de116f2c373'),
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
    d = pd.read_excel(raw('Data_QQ_WE_EP_Zenodo.xlsx')).iloc[1:].reset_index(drop=True)
    assert d.shape == (336, 41)
    d["id"] = range(1, 337)
    g, e, t, j = d.columns[4:8]
    d["cov_gender"] = d[g].map({"Perempuan": "female", "Laki-laki": "male"})
    d["cov_education"], d["cov_tenure"], d["cov_job_level"] = d[e], d[t], d[j]
    ALL = list(d.columns[8:41])
    d["cov_repeated_row"] = repeated(d, ALL)
    for name, stems, n in [("quiet_quitting", ("QQ",), 9), ("work_engagement", ("WE",), 17), ("productivity", ("PIE", "PEO"), 7)]:
        cols = [c for c in ALL if c.startswith(stems)]
        assert len(cols) == n, name
        write(f"harlianto_2026_{name}", d, cols, [1, 2, 3, 4, 5],
              ["cov_gender", "cov_education", "cov_tenure", "cov_job_level", "cov_repeated_row"])


if __name__ == "__main__":
    main()
