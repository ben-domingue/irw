#!/usr/bin/env python3
# Source: https://zenodo.org/records/16994562
# DOI: 10.5281/zenodo.16994562
# Candika, N. J., & Yee, M. (2025). Quiet Quitting, Employee Productivity, and Work Engagement [Data set]. Zenodo. https://doi.org/10.5281/zenodo.16994562
# Data: QQ_EP_WE_for_Zenodo.xlsx
# License: CC BY 4.0 (stated on the deposit)
# Codebook: none
# 231 bank employees. Quiet quitting (QQ, 20 items), employee productivity (EP, 18), work engagement (WE, 17), all 1-5.
# The file's first row holds the full statements and the second the item codes.
# Item text: quiet quitting shipped (Indonesian from the workbook's first row; follows the CC BY item pool of 10.1371/journal.pone.0317624). Not shipped,
# wording in the same row: work engagement (UWES, blocked) and productivity (follows the IWPQ, no grant located).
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
CACHE = os.path.join(ROOT, "automated_finding", "runs", "raw_cache", "candika_2025_quiet_quitting")
FILES = {
    'QQ_EP_WE_for_Zenodo.xlsx': ('https://zenodo.org/api/records/16994562/files/QQ%20EP%20WE%20for%20Zenodo.xlsx/content',
        'd618e76eda2e37ff30208a7099a08fe55180c51902da53fbcd70b92d92b3c7cb'),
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
    d = pd.read_excel(raw('QQ_EP_WE_for_Zenodo.xlsx'), header=1)
    assert d.shape == (231, 61)
    d["id"] = range(1, 232)
    d["cov_gender"] = d["Jenis Kelamin"].map({"Perempuan": "female", "Laki-laki": "male"})
    d["cov_birth_year"] = d["Tahun Kelahiran"]
    d["cov_job_level"] = d["Tingkat Jabatan"]
    d["cov_bank_tenure"] = d["Pengalaman di Perbankan"]
    for name, stem, n in [("quiet_quitting", "QQ", 20), ("productivity", "EP", 18), ("work_engagement", "WE", 17)]:
        write(f"candika_2025_{name}", d, [f"{stem}{i}" for i in range(1, n + 1)], [1, 2, 3, 4, 5],
              ["cov_gender", "cov_birth_year", "cov_job_level", "cov_bank_tenure"])


if __name__ == "__main__":
    main()
