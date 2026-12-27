#!/usr/bin/env python3
# Source: https://zenodo.org/records/20433745
# DOI: 10.5281/zenodo.20433745
# Fitzadryl, M. D. (2026). Data Kuesioner: Pengaruh Perilaku Menabung, Pengelolaan Pengeluaran, dan Perilaku Investasi terhadap Kesiapan Finansial Generasi Z dengan Perencanaan Keuangan sebagai Variabel Mediasi dan Literasi Keuangan sebagai Variabel Moderasi [Data set]. Zenodo. https://doi.org/10.5281/zenodo.20433745
# Data: an_Keuangan_sebagai_Variabel_Mediasi_dan_Literasi_Keuangan_sebagai_Variabel_Moderasi_Responses_.xlsx
# License: CC BY 4.0 (stated on the deposit)
# Codebook: none
# Generation Z in Indonesia (14-29 years), 504 people, 2026. resp is 1-5 as in the file; no anchor wording is given.
# Six blocks of six statements in the order of the variables named in the title and description.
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
CACHE = os.path.join(ROOT, "automated_finding", "runs", "raw_cache", "fitzadryl_2026_finance")
FILES = {
    'an_Keuangan_sebagai_Variabel_Mediasi_dan_Literasi_Keuangan_sebagai_Variabel_Moderasi_Responses_.xlsx': ('https://zenodo.org/api/records/20433745/files/Kuesioner%20-%20Pengaruh%20Perilaku%20Menabung,%20Pengelolaan%20Pengeluaran,%20dan%20Perilaku%20Investasi%20terhadap%20Kesiapan%20Finansial%20Generasi%20Z%20dengan%20Perencanaan%20Keuangan%20sebagai%20Variabel%20Mediasi%20dan%20Literasi%20Keuangan%20sebagai%20Variabel%20Moderasi%20(Responses).xlsx/content',
        '37103b3b0deb9908d790b940f614e0808e84e3990dc3b5f93fd52429e9fe3556'),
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
    d = pd.read_excel(raw('an_Keuangan_sebagai_Variabel_Mediasi_dan_Literasi_Keuangan_sebagai_Variabel_Moderasi_Responses_.xlsx'), sheet_name=0)
    assert len(d) == 504
    d["id"] = range(1, 504 + 1)
    head = [" ".join(str(c).split()) for c in d.columns]
    cols = list(d.columns)
    d["cov_gender"] = d[cols[1]].map({'Laki-laki': 'male', 'Perempuan': 'female'})
    d["cov_age_group"] = d[cols[2]].map({'14 - 17 Tahun': '14-17', '18 - 21 Tahun': '18-21', '22 - 25 Tahun': '22-25', '26 - 29 Tahun': '26-29'})
    d["cov_monthly_income"] = d[cols[3]].map({'< Rp5.000.000': 'under 5 million rupiah', 'Rp5.000.000 - Rp10.000.000': '5-10 million rupiah', 'Rp10.000.000 - Rp15.000.000': '10-15 million rupiah', 'Rp15.000.000 - Rp20.000.000': '15-20 million rupiah', '> Rp20.000.000': 'over 20 million rupiah'})
    d["cov_monthly_spending"] = d[cols[4]].map({'< Rp5.000.000': 'under 5 million rupiah', 'Rp5.000.000 - Rp10.000.000': '5-10 million rupiah', 'Rp10.000.000 - Rp15.000.000': '10-15 million rupiah', 'Rp15.000.000 - Rp20.000.000': '15-20 million rupiah', '> Rp20.000.000': 'over 20 million rupiah'})
    d["cov_manages_money_well"] = d[cols[5]].map({'Ya': 'yes', 'Tidak': 'no'})
    covs = ['cov_gender', 'cov_age_group', 'cov_monthly_income', 'cov_monthly_spending', 'cov_manages_money_well']
    # (table, first column, last column, item prefix, start of the first heading, start of the last heading)
    for table, a, b, p, first, last in [
        ('fitzadryl_2026_saving', 6, 11, 'sav',
         'Saya rutin menyisihkan uang di awal bula',
         'Saya sangat disiplin untuk tidak mengamb'),
        ('fitzadryl_2026_spending', 12, 17, 'spe',
         'Saya mencatat setiap pengeluaran secara ',
         'Saya meninjau kembali catatan pengeluara'),
        ('fitzadryl_2026_investing', 18, 23, 'inv',
         'Saya saat ini sudah memiliki portofolio ',
         'Saya tetap berkomitmen untuk terus berin'),
        ('fitzadryl_2026_planning', 24, 29, 'pla',
         'Saya telah menetapkan target keuangan ya',
         'Saya menyiapkan pos dana khusus di luar '),
        ('fitzadryl_2026_fin_literacy', 30, 35, 'lit',
         'Saya memahami dengan baik cara mengelola',
         'Saya memahami pentingnya proteksi asuran'),
        ('fitzadryl_2026_fin_readiness', 36, 41, 'rea',
         'Saya merasa sangat siap menghadapi penge',
         'Saya merasa bebas dari tekanan finansial'),
    ]:
        assert head[a].startswith(first) and head[b].startswith(last)
        write(table, d, {cols[c]: f"{p}{c - a + 1}" for c in range(a, b + 1)}, list(range(1, 6)), covs)


if __name__ == "__main__":
    main()
