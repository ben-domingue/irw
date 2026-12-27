#!/usr/bin/env python3
# Source: https://zenodo.org/records/21055002
# DOI: 10.5281/zenodo.21055002
# Rizal, S. N., & Darmawan, M. S. (2026). PERSEPSI KONSUMEN TERHADAP KEAMANAN PEMBAYARAN DIGITAL GOPAY DAN PENGARUHNYA TERHADAP MINAT BELI KONSUMEN PADA E-COMMERCE [Data set]. Zenodo. https://doi.org/10.5281/zenodo.21055002
# Data: _KEAMANAN_PEMBAYARAN_DIGITAL_GOPAY_DAN_PENGARUHNYA_TERHADAP_MINAT_BELI_KONSUMEN_PADA_E-COMMERCE.xlsx
# License: CC BY 4.0 (stated on the deposit)
# Codebook: none
# GoPay users who shop on e-commerce platforms in Indonesia, 100 people, 2026. resp is 1-5 as in the file; no anchor wording is given.
# The two blocks are the two variables of the title.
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
CACHE = os.path.join(ROOT, "automated_finding", "runs", "raw_cache", "rizal_2026_pay")
FILES = {
    '_KEAMANAN_PEMBAYARAN_DIGITAL_GOPAY_DAN_PENGARUHNYA_TERHADAP_MINAT_BELI_KONSUMEN_PADA_E-COMMERCE.xlsx': ('https://zenodo.org/api/records/21055002/files/Data%20Kuesioner%20PERSEPSI%20KONSUMEN%20TERHADAP%20KEAMANAN%20PEMBAYARAN%20DIGITAL%20GOPAY%20DAN%20PENGARUHNYA%20TERHADAP%20MINAT%20BELI%20KONSUMEN%20PADA%20E-COMMERCE.xlsx/content',
        '342c01aa2681522e32d1cda13bb072d0c9a844ef445476ec600247fc217e0e27'),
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
    d = pd.read_excel(raw('_KEAMANAN_PEMBAYARAN_DIGITAL_GOPAY_DAN_PENGARUHNYA_TERHADAP_MINAT_BELI_KONSUMEN_PADA_E-COMMERCE.xlsx'), sheet_name=0)
    assert len(d) == 100
    d["id"] = range(1, 100 + 1)
    head = [" ".join(str(c).split()) for c in d.columns]
    cols = list(d.columns)
    d["cov_age_group"] = d[cols[1]].map({'17 - 20': '17-20', '21 - 25': '21-25'})
    d["cov_gender"] = d[cols[2]].map({'Laki-laki': 'male', 'Perempuan': 'female'})
    d["cov_purchases_3m"] = d[cols[4]].map({'< 5 kali': 'under 5', '6 - 10 kali': '6-10', '> 10 kali': 'over 10'})
    covs = ['cov_age_group', 'cov_gender', 'cov_purchases_3m']
    # (table, first column, last column, item prefix, start of the first heading, start of the last heading)
    for table, a, b, p, first, last in [
        ('rizal_2026_pay_security', 6, 12, 'sec',
         'Saya percaya bahwa Gopay memiliki fitur ',
         'Saya tidak merasa khawatir atau cemas sa'),
        ('rizal_2026_pay_intention', 13, 15, 'int',
         'Saya merasa tenang dan nyaman saat melak',
         'Saya akan merekomendasikan penggunaan Go'),
    ]:
        assert head[a].startswith(first) and head[b].startswith(last)
        write(table, d, {cols[c]: f"{p}{c - a + 1}" for c in range(a, b + 1)}, list(range(1, 6)), covs)


if __name__ == "__main__":
    main()
