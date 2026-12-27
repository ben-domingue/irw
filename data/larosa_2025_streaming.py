#!/usr/bin/env python3
# Source: https://zenodo.org/records/17376354
# DOI: 10.5281/zenodo.17376354
# Larosa, K., & Gunawan, S. (2025). Open Data_Rekapitulasi Jawaban Responden [Data set]. Zenodo. https://doi.org/10.5281/zenodo.17376354
# Data: RM_1.xlsx
# License: CC BY 4.0 (stated on the deposit)
# Codebook: none
# Users of video streaming platforms in Indonesia, 243 people of whom 238 had used one and were asked the questions, 2025. resp is 1-4 as in the file; no anchor wording is given.
# The prefix of each item is the tag that opens its heading ([PA], [CV], [SM], [CE], [PV], [VB]); the tags are not spelled out, and the construct names are read from the statements. The region of residence is left out. zenodo.17376345 holds the same file.
# Items are the statement columns of the workbook; codes are a block prefix and the position inside the block, and the first and last heading of every block are checked.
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
CACHE = os.path.join(ROOT, "automated_finding", "runs", "raw_cache", "larosa_2025_streaming")
FILES = {
    'RM_1.xlsx': ('https://zenodo.org/api/records/17376354/files/RM%201.xlsx/content',
        'ba46c451ae98ce04d0dc5ce1fe5f08a2be78dcab9ebd0d7b7982d65b78055527'),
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
    d = pd.read_excel(raw('RM_1.xlsx'), sheet_name=0)
    assert len(d) == 243
    d["id"] = range(1, 243 + 1)
    head = [" ".join(str(c).split()) for c in d.columns]
    cols = list(d.columns)
    d["cov_age_group"] = d[cols[1]].map({'17 - 28 tahun': '17-28', '29 - 45 tahun': '29-45'})
    d["cov_gender"] = d[cols[2]].map({'Perempuan': 'female', 'Laki laki': 'male'})
    covs = ['cov_age_group', 'cov_gender']
    d = d[d[cols[4]] == "Ya"]
    assert len(d) == 238
    # (table, first column, last column, item prefix, start of the first heading, start of the last heading)
    for table, a, b, p, first, last in [
        ('larosa_2025_stream_accessibility', 5, 8, 'PA',
         '[PA] Saya mudah memahami tampilan platfo',
         '[PA] Platform video streaming menyediaka'),
        ('larosa_2025_stream_content', 9, 12, 'CV',
         '[CV] Platform video streaming menyediaka',
         '[CV] Platform video streaming secara rut'),
        ('larosa_2025_stream_social', 13, 16, 'SM',
         '[SM] Saya merasa mudah membagikan konten',
         '[SM] Platform video streaming menggunaka'),
        ('larosa_2025_stream_engagement', 17, 21, 'CE',
         '[CE] Saya merasa antusias saat menonton ',
         '[CE] Saya bersedia menonton ulang konten'),
        ('larosa_2025_stream_value', 22, 25, 'PV',
         '[PV] Biaya berlangganan platform video s',
         '[PV] Saya puas dengan pengalaman saya se'),
        ('larosa_2025_stream_viewing', 26, 30, 'VB',
         '[VB] Saya sering menggunakan platform vi',
         '[VB] Saya sering memberikan ulasan (misa'),
    ]:
        assert head[a].startswith(first) and head[b].startswith(last)
        write(table, d, {cols[c]: f"{p}{c - a + 1}" for c in range(a, b + 1)}, list(range(1, 5)), covs)


if __name__ == "__main__":
    main()
