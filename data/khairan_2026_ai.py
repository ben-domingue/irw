#!/usr/bin/env python3
# Source: https://zenodo.org/records/23451379
# DOI: 10.5281/zenodo.23451379
# Khairan, P. (2026). DATA RESPONDEN_Kuesioner Analisis Perbandingan Personalisasi Layanan Berbasis Artificial Intelligence terhadap Kepuasan Pelanggan pada E-Commerce [Data set]. Zenodo. https://doi.org/10.5281/zenodo.23451379
# Data: RESEARCH_METHODOLOGY_RESPONSES.xlsx
# License: CC BY 4.0 (stated on the deposit)
# Codebook: none
# Users of two Indonesian e-commerce platforms (named Toko Oren and TShop in the form), 2026. 325 rows; the one who declined consent and those who said they were under 15 are left out. resp is 1-5 as in the file; no anchor wording is given.
# Every heading starts with a block label shared by two statements; the tables follow the three variables of the title (personalisation, trust, satisfaction). The town of residence is left out.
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
CACHE = os.path.join(ROOT, "automated_finding", "runs", "raw_cache", "khairan_2026_ai")
FILES = {
    'RESEARCH_METHODOLOGY_RESPONSES.xlsx': ('https://zenodo.org/api/records/23451379/files/RESEARCH%20METHODOLOGY%20RESPONSES.xlsx/content',
        '39c0c690d72ab58ac0c20be1be28abc0e88b174651bae2ce9a7d8dde09165c3f'),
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
    d = pd.read_excel(raw('RESEARCH_METHODOLOGY_RESPONSES.xlsx'), sheet_name=0)
    assert len(d) == 325
    d["id"] = range(1, 325 + 1)
    head = [" ".join(str(c).split()) for c in d.columns]
    cols = list(d.columns)
    d["cov_platform_rated"] = d[cols[12]].map({'Toko Oren': 'Toko Oren', 'TShop': 'TShop'})
    d["cov_age_group"] = d[cols[5]].map({'15-16 Tahun': '15-16', '17-20 Tahun': '17-20', '21-24 Tahun': '21-24', '25-28 Tahun': '25-28', '29-32 Tahun': '29-32', '33-36 Tahun': '33-36', '>36 Tahun': 'over 36'})
    d["cov_gender"] = d[cols[6]].map({'Laki-laki': 'male', 'Perempuan': 'female'})
    d["cov_education"] = d[cols[9]].map({'SMA/SMK/MA': 'high school', 'Sarjana (S1)': 'bachelor', 'Sarjana  (D4)': 'applied bachelor', 'Diploma (D1-D3)': 'diploma', 'Magister (S2)': 'master'})
    d["cov_purchases_3m"] = d[cols[13]].map({'Tidak berbelanja dalam 3 bulan terakhir': '0', '1 Kali': '1', '2-3 Kali': '2-3', '4-5 Kali': '4-5', '6-10 Kali': '6-10', 'Lebih dari 10 Kali': 'over 10'})
    covs = ['cov_platform_rated', 'cov_age_group', 'cov_gender', 'cov_education', 'cov_purchases_3m']
    d = d[d[cols[1]].str.startswith("Ya") & (d[cols[2]] == "Ya")]
    assert len(d) == 314
    # (table, first column, last column, item prefix, start of the first heading, start of the last heading)
    for table, a, b, p, first, last in [
        ('khairan_2026_ai_personalisation', 15, 22, 'per',
         'RELEVANSI REKOMENDASI AI memberikan reko',
         'PENGALAMAN INTERAKSI AI memberikan respo'),
        ('khairan_2026_ai_trust', 23, 34, 'tru',
         'KETEPATAN INFORMASI Informasi yang diber',
         'PRIVASI DATA Saya nyaman memberikan data'),
        ('khairan_2026_ai_satisfaction', 35, 44, 'sat',
         'KEPUASAN LAYANAN Saya puas secara keselu',
         'NILAI YANG DIRASAKAN Saya akan terus men'),
    ]:
        assert head[a].startswith(first) and head[b].startswith(last)
        write(table, d, {cols[c]: f"{p}{c - a + 1}" for c in range(a, b + 1)}, list(range(1, 6)), covs)


if __name__ == "__main__":
    main()
