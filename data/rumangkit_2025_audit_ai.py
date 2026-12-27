#!/usr/bin/env python3
# Source: https://zenodo.org/records/15230492
# DOI: 10.5281/zenodo.15230492
# Rumangkit, S. (2025). Dataset Questionnaire Use In AI Audit Auditor and Auditor Performance [Data set]. Zenodo. https://doi.org/10.5281/zenodo.15230492
# Data: Dataset_AI_In_Audit_and_Auditor_Performance.xlsx
# License: CC BY 4.0 (stated on the deposit)
# Codebook: none
# 106 auditors, 25 questions in five blocks of five. The deposit names five variables; the block order follows the content of the questions (use, human error, acceptance, challenges, performance). The codes are ours: USE, ERR, ACC, CHA, PER plus the position in the block.
# Industry and position are free text and are not used.
# The deposit does not say which end of the scale is agreement.
# Item text: shipped (column headings in Indonesian; the English is ours).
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
CACHE = os.path.join(ROOT, "automated_finding", "runs", "raw_cache", "rumangkit_2025_audit_ai")
FILES = {
    'Dataset_AI_In_Audit_and_Auditor_Performance.xlsx': ('https://zenodo.org/api/records/15230492/files/Dataset_AI%20In%20Audit%20and%20Auditor%20Performance.xlsx/content',
        '863b0b4309b575d077e510716404466e7e4df6fd82d840d579d3011940bbe1a0'),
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
    d = pd.read_excel(raw('Dataset_AI_In_Audit_and_Auditor_Performance.xlsx'))
    d.columns = [str(c).strip() for c in d.columns]
    heads = list(d.columns[7:32])
    assert heads[0].startswith("Sistem AI yang digunakan") and heads[5].startswith("AI membantu mengurangi risiko") and heads[10].startswith("Auditor merasa nyaman")
    assert heads[15].startswith("Terdapat hambatan") and heads[20].startswith("Penggunaan AI telah terbukti")
    d = d.rename(columns=dict(zip(heads, [f"{p}{i}" for p in ("USE", "ERR", "ACC", "CHA", "PER") for i in range(1, 6)])))
    assert len(d) == 106
    d["id"] = range(1, 107)
    d["cov_gender"] = d["Jenis Kelamin"].map({"Perempuan": "female", "Laki-Laki": "male"})
    d["cov_education"] = d["Tingkat Pendidikan"]
    d["cov_experience"] = d["Pengalaman Kerja"]
    scales = {
        'use': [f"USE{i}" for i in range(1, 6)],
        'error_reduction': [f"ERR{i}" for i in range(1, 6)],
        'acceptance': [f"ACC{i}" for i in range(1, 6)],
        'challenges': [f"CHA{i}" for i in range(1, 6)],
        'performance': [f"PER{i}" for i in range(1, 6)],
    }
    every = [c for v in scales.values() for c in v]
    d["cov_repeated_row"] = repeated(d, every)
    covs = ['cov_gender', 'cov_education', 'cov_experience', 'cov_repeated_row']
    for name, items in scales.items():
        write("rumangkit_2025_audit_ai_" + name, d, items, list(range(1, 6)), covs)


if __name__ == "__main__":
    main()
