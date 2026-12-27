#!/usr/bin/env python3
# Source: https://zenodo.org/records/23490655
# DOI: 10.5281/zenodo.23490655
# Zulfi, L. M., & Putri, N. B. (2026). PENGARUH KETERGANTUNGAN ARTIFICIAL INTELLIGENCE TERHADAP PRODUKTIVITAS KERJA INDIVIDU [Data set]. Zenodo. https://doi.org/10.5281/zenodo.23490655
# Data: h_Ketergantungan_Artificial_Intelligence_terhadap_Produktivitas_Kerja_Individu_Responses_FIX-11.xlsx
# License: CC BY 4.0 (stated on the deposit)
# Codebook: none
# University students in Indonesia who use AI tools, 306 people, 2026. resp is 1-5 as in the file; no anchor wording is given.
# The blocks and their names are the section labels that open the first heading of each block (Ketergantungan AI, Kemampuan Adaptasi Digital, Produktivitas Kerja Individu, Literasi Digital, Kepercayaan pada AI). The province is left out. Rows that repeat an earlier row on every answer are left out.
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
CACHE = os.path.join(ROOT, "automated_finding", "runs", "raw_cache", "zulfi_2026_ai")
FILES = {
    'h_Ketergantungan_Artificial_Intelligence_terhadap_Produktivitas_Kerja_Individu_Responses_FIX-11.xlsx': ('https://zenodo.org/api/records/23490655/files/%20Pengaruh%20Ketergantungan%20Artificial%20Intelligence%20terhadap%20Produktivitas%20Kerja%20Individu%20(Responses)FIX-11.xlsx/content',
        '77aade0ca958cd02d678bb30756622e2b5bff9053235887b3db9c120c7dfcd3a'),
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
    d = pd.read_excel(raw('h_Ketergantungan_Artificial_Intelligence_terhadap_Produktivitas_Kerja_Individu_Responses_FIX-11.xlsx'), sheet_name=0)
    assert len(d) == 306
    d["id"] = range(1, 306 + 1)
    head = [" ".join(str(c).split()) for c in d.columns]
    cols = list(d.columns)
    d["cov_age_group"] = d[cols[4]].map({'18–20 tahun': '18-20', '21–23 tahun': '21-23', '24–26 tahun': '24-26', '27–30 tahun': '27-30'})
    d["cov_gender"] = d[cols[5]].map({'Laki-laki': 'male', 'Perempuan': 'female'})
    d["cov_education"] = d[cols[8]].map({'SMA/SMK/sederajat': 'high school', 'Sarjana (S1)': 'bachelor', 'Diploma (D1–D4)': 'diploma'})
    d["cov_ai_use_frequency"] = d[cols[12]].map({'Kurang dari sekali dalam seminggu': 'less than once a week', 'Sekali dalam seminggu': 'once a week', '2–3 kali dalam seminggu': '2-3 times a week', '4–6 kali dalam seminggu': '4-6 times a week', 'Setiap hari': 'every day'})
    covs = ['cov_age_group', 'cov_gender', 'cov_education', 'cov_ai_use_frequency']
    rep = repeated(d, cols[15:43])
    print("rows repeating an earlier row on all answers:", int(rep.sum()))
    d = d[rep == 0].copy()
    # (table, first column, last column, item prefix, start of the first heading, start of the last heading)
    for table, a, b, p, first, last in [
        ('zulfi_2026_ai_dependence', 15, 20, 'dep',
         'A. Ketergantungan AI (X) Saya sering men',
         'Penggunaan AI sudah menjadi bagian rutin'),
        ('zulfi_2026_digital_adaptation', 21, 25, 'ada',
         'B. Kemampuan Adaptasi Digital (M) Saya d',
         'Saya cepat pulih ketika menghadapi kegag'),
        ('zulfi_2026_ai_productivity', 26, 31, 'pro',
         'Produktivitas Kerja Individu (Y) Penggun',
         'Kinerja saya tetap konsisten sejak rutin'),
        ('zulfi_2026_digital_literacy', 32, 36, 'lit',
         'Literasi Digital (Z1) Saya memahami cara',
         'Saya memahami etika dalam penggunaan tek'),
        ('zulfi_2026_ai_trust', 37, 42, 'tru',
         'Kepercayaan pada AI (Z2) Saya yakin hasi',
         'Saya percaya bahwa AI dapat membantu men'),
    ]:
        assert head[a].startswith(first) and head[b].startswith(last)
        write(table, d, {cols[c]: f"{p}{c - a + 1}" for c in range(a, b + 1)}, list(range(1, 6)), covs)


if __name__ == "__main__":
    main()
