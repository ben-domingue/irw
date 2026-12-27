#!/usr/bin/env python3
# Source: https://zenodo.org/records/23491665
# DOI: 10.5281/zenodo.23491665
# athazu (2026). Kuesiner Pengaruh Artificial Intelligence terhadap Efisiensi Proses Bisnis melalui Pengambilan Keputusan Manajemen pada UMKM Sektor Ekonomi Kreatif [Data set]. Zenodo. https://doi.org/10.5281/zenodo.23491665
# Data: es_Bisnis_melalui_Pengambilan_Keputusan_Manajemen_pada_UMKM_Sektor_Ekonomi_Kreatif_2_Jawaban_1_.xlsx
# License: CC BY 4.0 (stated on the deposit)
# Codebook: none
# Owners and staff of small businesses in the creative sector in Indonesia, 299 people, 2026. The record's creator is given only as "athazu". resp is 1-5 as in the file; no anchor wording is given.
# Three blocks of ten statements in the order of the variables of the title. The region is left out.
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
CACHE = os.path.join(ROOT, "automated_finding", "runs", "raw_cache", "athazu_2026_sme")
FILES = {
    'es_Bisnis_melalui_Pengambilan_Keputusan_Manajemen_pada_UMKM_Sektor_Ekonomi_Kreatif_2_Jawaban_1_.xlsx': ('https://zenodo.org/api/records/23491665/files/Pengaruh%20Artificial%20Intelligence%20terhadap%20Efisiensi%20Proses%20Bisnis%20melalui%20Pengambilan%20Keputusan%20Manajemen%20pada%20UMKM%20Sektor%20Ekonomi%20Kreatif%20(2)%20(Jawaban)%20(1).xlsx/content',
        '67c3292b14682c5d4d6555ac814b6ac6f5d8060acb52149cf8f007062c212814'),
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
    d = pd.read_excel(raw('es_Bisnis_melalui_Pengambilan_Keputusan_Manajemen_pada_UMKM_Sektor_Ekonomi_Kreatif_2_Jawaban_1_.xlsx'), sheet_name=0)
    assert len(d) == 299
    d["id"] = range(1, 299 + 1)
    head = [" ".join(str(c).split()) for c in d.columns]
    cols = list(d.columns)
    d["cov_age_group"] = d[cols[2]].map({'Di bawah 18 tahun': 'under 18', '18–24 tahun': '18-24', '25–34 tahun': '25-34', '35–44 tahun': '35-44', '44 tahun keatas': 'over 44'})
    d["cov_gender"] = d[cols[3]].map({'Laki-laki': 'male', 'Perempuan': 'female'})
    d["cov_role"] = d[cols[4]].map({'Owner/ Founder': 'owner or founder', 'Karyawan': 'employee', 'Manager': 'manager', 'CEO/ Direktur': 'CEO or director'})
    d["cov_employees"] = d[cols[5]].map({'0 (usaha sendiri)': '0', '1-4 orang': '1-4', '5-19 orang': '5-19', '20-99 orang': '20-99', 'lebih dari 100': 'over 100'})
    d["cov_business_age"] = d[cols[6]].map({'Kurang dari 1 tahun': 'under 1 year', '1 – 3 Tahun': '1-3 years', '4–5 tahun': '4-5 years', 'Lebih dari 5 tahun': 'over 5 years'})
    covs = ['cov_age_group', 'cov_gender', 'cov_role', 'cov_employees', 'cov_business_age']
    # (table, first column, last column, item prefix, start of the first heading, start of the last heading)
    for table, a, b, p, first, last in [
        ('athazu_2026_sme_ai_use', 9, 18, 'use',
         'UMKM saya secara aktif menggunakan tekno',
         'Penggunaan AI telah disesuaikan dengan k'),
        ('athazu_2026_sme_ai_decisions', 19, 28, 'dec',
         'AI membantu saya memperoleh informasi ya',
         'AI membantu saya mengevaluasi informasi '),
        ('athazu_2026_sme_ai_efficiency', 29, 38, 'eff',
         'Penggunaan AI membantu UMKM saya menyele',
         'Secara keseluruhan, penggunaan AI mening'),
    ]:
        assert head[a].startswith(first) and head[b].startswith(last)
        write(table, d, {cols[c]: f"{p}{c - a + 1}" for c in range(a, b + 1)}, list(range(1, 6)), covs)


if __name__ == "__main__":
    main()
