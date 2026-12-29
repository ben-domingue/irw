#!/usr/bin/env python3
# Source: https://zenodo.org/records/22121454
# DOI: 10.5281/zenodo.22121454
# Gusti, A. (2026). PENGARUH KOMPETENSI AUDITOR DAN SKEPTISISME PROFESIONAL TERHADAP PEMANFAATAN TEKNOLOGI ARTIFICIAL INTELLIGENCE (AI) PADA AUDITOR KANTOR AKUNTAN PUBLIK DI KOTA SURABAYA [Data set]. Zenodo. https://doi.org/10.5281/zenodo.22121454
# Data: OLOGI_ARTIFICIAL_INTELLIGENCE_AI_PADA_AUDITOR_KANTOR_AKUNTAN_PUBLIK_DI_KOTA_SURABAYA_Responses_.xlsx
# License: CC BY 4.0 (stated on the deposit)
# Codebook: none
# Auditors at public accounting firms in Surabaya, Indonesia, 100 people, 2026 (the form's response sheet). resp is 1-5 as in the file; no anchor wording is given.
# The three blocks are the three variables of the title, in order.
# Items are the statement columns of the workbook; codes are a block prefix and the position inside the block, and the first and last heading of every block are checked.
# Item text: not shipped -- the headings hold Indonesian statements that also appear in earlier theses on auditor competence, so they are not the depositors' own; the wording is in the RESPONSES (GFORM) sheet.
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
CACHE = os.path.join(ROOT, "automated_finding", "runs", "raw_cache", "gusti_2026_auditor")
FILES = {
    'OLOGI_ARTIFICIAL_INTELLIGENCE_AI_PADA_AUDITOR_KANTOR_AKUNTAN_PUBLIK_DI_KOTA_SURABAYA_Responses_.xlsx': ('https://zenodo.org/api/records/22121454/files/PENGARUH%20KOMPETENSI%20AUDITOR%20DAN%20SKEPTISME%20PROFESIONAL%20TERHADAP%20PEMANFAATAN%20TEKNOLOGI%20ARTIFICIAL%20INTELLIGENCE%20(AI)%20PADA%20AUDITOR%20KANTOR%20AKUNTAN%20PUBLIK%20DI%20KOTA%20SURABAYA%20(Responses).xlsx/content',
        '5bf773316c070e93aa80fabaaa8cc8da0f8bac65893edf7952610cd1e8413d5e'),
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
    d = pd.read_excel(raw('OLOGI_ARTIFICIAL_INTELLIGENCE_AI_PADA_AUDITOR_KANTOR_AKUNTAN_PUBLIK_DI_KOTA_SURABAYA_Responses_.xlsx'), sheet_name='RESPONSES (GFORM)')
    assert len(d) == 100
    d["id"] = range(1, 100 + 1)
    head = [" ".join(str(c).split()) for c in d.columns]
    cols = list(d.columns)
    d["cov_gender"] = d[cols[1]].map({'Perempuan': 'female', 'Laki - Laki': 'male'})
    d["cov_education"] = d[cols[2]].map({'D3': 'diploma', 'S1': 'bachelor', 'S2': 'master', 'S3': 'doctorate'})
    d["cov_position"] = d[cols[3]].map({'JUNIOR AUDITOR': 'junior auditor', 'SENIOR AUDITOR': 'senior auditor', 'SUPERVISOR AUDITOR': 'supervisor', 'INTERNSHIP': 'intern', 'AUDIT MANAGER': 'audit manager'})
    d["cov_experience"] = d[cols[4]].map({'< 1 Tahun': 'under 1 year', '1 - 3 Tahun': '1-3 years', '> 3 Tahun': 'over 3 years', '> 5 Tahun': 'over 5 years', '> 10 Tahun': 'over 10 years'})
    d["cov_age_group"] = d[cols[5]].map({'17 - 25 Tahun': '17-25', '26 - 35 Tahun': '26-35', '36 - 45 Tahun': '36-45', '> 45 Tahun': 'over 45'})
    covs = ['cov_gender', 'cov_education', 'cov_position', 'cov_experience', 'cov_age_group']
    # (table, first column, last column, item prefix, start of the first heading, start of the last heading)
    for table, a, b, p, first, last in [
        ('gusti_2026_auditor_competence', 6, 10, 'ka',
         'Seorang auditor telah memiliki banyak pe',
         'Selain pendidikan formal, auditor juga m'),
        ('gusti_2026_auditor_skepticism', 11, 15, 'sp',
         'Selama melaksanakan audit, saya tidak la',
         'Selama melaksanakan audit, saya berdisku'),
        ('gusti_2026_auditor_ai', 16, 20, 'ai',
         'Penggunaan teknologi Artificial Intellig',
         'Dengan bantuan teknologi AI, saya dapat '),
    ]:
        assert head[a].startswith(first) and head[b].startswith(last)
        write(table, d, {cols[c]: f"{p}{c - a + 1}" for c in range(a, b + 1)}, list(range(1, 6)), covs)


if __name__ == "__main__":
    main()
