#!/usr/bin/env python3
# Source: https://zenodo.org/records/14523874
# DOI: 10.5281/zenodo.14523874
# Juanda, M., Reynaldo, C., Hanggara, C. V., & Condrobimo, A. R. (2024). The Impact of Artificial Intelligence Art on Freelance Digital Art Among Students [Data set]. Zenodo. https://doi.org/10.5281/zenodo.14523874
# Data: ficial_Intelligence_Art_Terhadap_Pekerjaan_Freelance_Digital_Art_di_Kalangan_Mahasiswa_Jawaban_.xlsx
# License: CC BY 4.0 (stated on the deposit)
# Codebook: none
# 296 Indonesian students who have used AI art tools. 21 statements, 1-6, in seven sets of three: ease of use, (no) anxiety, performance expectation,
# intention, facilitating conditions, (no) risk, social influence. The column headers are the full statements; the code q1-q21 is the position of the
# statement in the file (q1 is the sixth column). Place of residence and tools used are left out.
# cov_repeated_row marks later rows that repeat an earlier row's answers to all items of the tables below.
# Item text: not shipped -- Indonesian wording is in the column headers; it follows the UTAUT constructs, and adapted UTAUT sets are held.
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
CACHE = os.path.join(ROOT, "automated_finding", "runs", "raw_cache", "juanda_2024_ai_art")
FILES = {
    'ficial_Intelligence_Art_Terhadap_Pekerjaan_Freelance_Digital_Art_di_Kalangan_Mahasiswa_Jawaban_.xlsx': ('https://zenodo.org/api/records/14523874/files/Kuesioner%20Dampak%20Artificial%20Intelligence%20Art%20Terhadap%20Pekerjaan%20Freelance%20Digital%20Art%20di%20Kalangan%20Mahasiswa%20(Jawaban).xlsx/content',
        '98914da0b72f461404b4e989b81b73cbbaa54516917f9e7523b08ed2cb1d26cd'),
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
    d = pd.read_excel(raw('ficial_Intelligence_Art_Terhadap_Pekerjaan_Freelance_Digital_Art_di_Kalangan_Mahasiswa_Jawaban_.xlsx'))
    assert d.shape == (296, 26)
    statements = list(d.columns[5:26])
    items = {c: f"q{i}" for i, c in enumerate(statements, 1)}
    d["id"] = range(1, 297)
    d["cov_age_group"] = d["Umur"]
    d["cov_gender"] = d["Jenis Kelamin"].map({"Perempuan": "female", "Laki - Laki": "male"})
    ALL = statements
    d["cov_repeated_row"] = repeated(d, ALL)
    write("juanda_2024_ai_art_acceptance", d, items, [1, 2, 3, 4, 5, 6], ["cov_age_group", "cov_gender", "cov_repeated_row"])


if __name__ == "__main__":
    main()
