#!/usr/bin/env python3
# Source: https://zenodo.org/records/15665339
# DOI: 10.5281/zenodo.15665339
# Lim, F. (2025). Responden Data [Data set]. Zenodo. https://doi.org/10.5281/zenodo.15665339
# Data: Responden_Book.xlsx
# License: CC BY 4.0 (stated on the deposit)
# Codebook: none
# Employees in Indonesia, 340 people, 2025; the deposit does not describe the sample further. resp is 1-5 as in the file; no anchor wording is given.
# Item codes are the codes in brackets at the end of each heading (HPWS1-HPWS13, PS1-PS6, SL1-SL7, EC1-EC6).
# Items are the statement columns of the workbook; codes are a block prefix and the position inside the block, and the first and last heading of every block are checked.
# Item text: not shipped -- the headings hold Indonesian statements that follow published scales (psychological safety, employee creativity) whose terms are not established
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
CACHE = os.path.join(ROOT, "automated_finding", "runs", "raw_cache", "lim_2025_work")
FILES = {
    'Responden_Book.xlsx': ('https://zenodo.org/api/records/15665339/files/Responden%20Book.xlsx/content',
        'a63c26aedb49485da0a58f1cc9ae8b41f01272804e91005596e1801c5f651638'),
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
    d = pd.read_excel(raw('Responden_Book.xlsx'), sheet_name=0)
    assert len(d) == 340
    d["id"] = range(1, 340 + 1)
    head = [" ".join(str(c).split()) for c in d.columns]
    cols = list(d.columns)
    covs = []
    # (table, first column, last column, item prefix, start of the first heading, start of the last heading)
    for table, a, b, p, first, last in [
        ('lim_2025_hpws', 0, 12, 'HPWS',
         'Proses seleksi Karyawan di Perusahaan sa',
         'Penilaian kinerja dilakukan secara rutin'),
        ('lim_2025_psych_safety', 13, 18, 'PS',
         'Karyawan perusahaan saya saat ini saling',
         'Saya secara aktif terlibat dalam berbagi'),
        ('lim_2025_supportive_leader', 19, 25, 'SL',
         'Saya dapat mengandalkan atasan saya untu',
         'Atasan saya membuat saya merasa nyaman u'),
        ('lim_2025_employee_creativity', 26, 31, 'EC',
         'Saya sering menyarankan ide-ide kreatif ',
         'Ketika tren baru muncul. Saya biasanya m'),
    ]:
        assert head[a].startswith(first) and head[b].startswith(last)
        write(table, d, {cols[c]: f"{p}{c - a + 1}" for c in range(a, b + 1)}, list(range(1, 6)), covs)


if __name__ == "__main__":
    main()
