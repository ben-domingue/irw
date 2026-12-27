#!/usr/bin/env python3
# Source: https://zenodo.org/records/20604417
# DOI: 10.5281/zenodo.20604417
# Marcel, E., Yulnizar, P. N., & Halizath, A. N. (2026). DataSet Kuesioner Penelitian Peran Work Environment dan Employee Engagement dalam Meningkatkan Employee Performance [Data set]. Zenodo. https://doi.org/10.5281/zenodo.20604417
# Data: Kuesioner_Penelitian_Responses_.xlsx
# License: CC BY 4.0 (stated on the deposit)
# Codebook: none
# Employees in Indonesia, 111 people, 2026. resp is 1-5 as in the file; no anchor wording is given.
# The three blocks are the three variables of the title, in order.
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
CACHE = os.path.join(ROOT, "automated_finding", "runs", "raw_cache", "marcel_2026_work")
FILES = {
    'Kuesioner_Penelitian_Responses_.xlsx': ('https://zenodo.org/api/records/20604417/files/Kuesioner%20Penelitian%20(Responses).xlsx/content',
        'd8dae6080fc2a0dc914f6758ed6123d35febc682a7d9d270397335f4ee3bfa2a'),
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
    d = pd.read_excel(raw('Kuesioner_Penelitian_Responses_.xlsx'), sheet_name=0)
    assert len(d) == 111
    d["id"] = range(1, 111 + 1)
    head = [" ".join(str(c).split()) for c in d.columns]
    cols = list(d.columns)
    d["cov_gender"] = d[cols[1]].map({'L': 'male', 'P': 'female'})
    d["cov_generation"] = d[cols[2]].map({'Gen Z': 'Gen Z', 'Gen Milenial': 'Millennial', 'Gen X': 'Gen X'})
    d["cov_tenure"] = d[cols[3]].map({'< 2 Tahun': 'under 2 years', '3 - 5 Tahun': '3-5 years', '6 - 10 Tahun': '6-10 years', '> 10 Tahun': 'over 10 years'})
    covs = ['cov_gender', 'cov_generation', 'cov_tenure']
    # (table, first column, last column, item prefix, start of the first heading, start of the last heading)
    for table, a, b, p, first, last in [
        ('marcel_2026_work_environment', 4, 9, 'we',
         'Apakah lingkungan kerja di tempat Anda b',
         'Apakah atasan memberikan perhatian terha'),
        ('marcel_2026_engagement', 10, 15, 'ee',
         'Apakah Anda memiliki semangat tinggi dal',
         'Apakah Anda terlibat penuh dalam setiap '),
        ('marcel_2026_performance', 16, 29, 'ep',
         'Apakah Anda menghasilkan pekerjaan denga',
         'Apakah Anda menjaga sikap profesional da'),
    ]:
        assert head[a].startswith(first) and head[b].startswith(last)
        write(table, d, {cols[c]: f"{p}{c - a + 1}" for c in range(a, b + 1)}, list(range(1, 6)), covs)


if __name__ == "__main__":
    main()
