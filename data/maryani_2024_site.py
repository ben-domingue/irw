#!/usr/bin/env python3
# Source: https://zenodo.org/records/14249479
# DOI: 10.5281/zenodo.14249479
# Maryani, M. (2024). Data Kuesioner [Data set]. Zenodo. https://doi.org/10.5281/zenodo.14249479
# Data: Data_Kuisioner_Research_FARIS.xlsx
# License: CC BY 4.0 (stated on the deposit)
# Codebook: none
# Indonesian online survey about the culinary website Wakuliner.com, 201 people; those who had not used the site were asked to look at it first. resp is 1-5 as in the file; no anchor wording is given.
# The blocks follow the wording and order of the statements; the workbook has no scale names. Columns 13, 14, 18 and 33 hold one answer each and are left out, so the item numbers skip. Also not used: columns 24-26 (three mixed statements on personal interest and community), 45-47 and 49 (loyalty; the last is negated), the free-text suggestions and the place of residence.
# Items are the statement columns of the workbook; codes are a block prefix and the position inside the block, and the first and last heading of every block are checked.
# Item text: shipped for design, brand relationship and brand experience (column headings); not for usability and information, whose headings are Indonesian versions of WebQual 4.0 items (Barnes and Vidgen), terms not established.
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
CACHE = os.path.join(ROOT, "automated_finding", "runs", "raw_cache", "maryani_2024_site")
FILES = {
    'Data_Kuisioner_Research_FARIS.xlsx': ('https://zenodo.org/api/records/14249479/files/Data%20Kuisioner%20Research%20FARIS.xlsx/content',
        'e847fa52a864c92d5940939a2b0974edae51c16047089da10bf121830c456b5b'),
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
    d = pd.read_excel(raw('Data_Kuisioner_Research_FARIS.xlsx'), sheet_name=0)
    assert len(d) == 201
    d["id"] = range(1, 201 + 1)
    head = [" ".join(str(c).split()) for c in d.columns]
    cols = list(d.columns)
    d["cov_age_group"] = d[cols[1]].map({'17 - 25 tahun': '17-25', '26 - 35 tahun': '26-35', '36- 45 tahun': '36-45', '45 - 54 tahun': '45-54', '> 55 tahun': 'over 55'})
    d["cov_gender"] = d[cols[2]].map({'Laki-laki': 'male', 'Perempuan': 'female'})
    d["cov_knew_site"] = d[cols[4]].map({'Ya, saya tahu': 'yes', 'Tidak, saya tidak tahu': 'no'})
    d["cov_used_site"] = d[cols[5]].map({'Ya. saya pernah': 'yes', 'Tidak, saya tidak pernah': 'no'})
    covs = ['cov_age_group', 'cov_gender', 'cov_knew_site', 'cov_used_site']
    # (table, first column, last column, item prefix, start of the first heading, start of the last heading)
    for table, a, b, p, first, last in [
        ('maryani_2024_site_usability', 7, 11, 'usab',
         'Saya merasa Wakuliner.com mudah untuk di',
         'Saya merasa Wakuliner.com memiliki tampi'),
        ('maryani_2024_site_information', 12, 23, 'info',
         'Saya merasa Wakuliner.com memiliki tampi',
         'Saya merasa Wakuliner.com memberikan kea'),
        ('maryani_2024_site_design', 27, 33, 'des',
         'Saya merasa Wakuliner.com menggunakan ta',
         'Saya merasa Wakuliner.com memiliki rasa '),
        ('maryani_2024_site_brand_relationship', 34, 39, 'rel',
         'Saya merasa percaya menggunakan website ',
         'Saya merasa adanya kualitas komunikasi d'),
        ('maryani_2024_site_brand_experience', 40, 44, 'exp',
         'Saya merasakan Sense Experience (melibat',
         'Saya merasakan Relate Experience (meliba'),
    ]:
        assert head[a].startswith(first) and head[b].startswith(last)
        write(table, d, {cols[c]: f"{p}{c - a + 1}" for c in range(a, b + 1) if c not in (13, 14, 18, 33)}, list(range(1, 6)), covs)


if __name__ == "__main__":
    main()
