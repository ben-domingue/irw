#!/usr/bin/env python3
# Source: https://zenodo.org/records/16737869
# DOI: 10.5281/zenodo.16737869
# Eliezer, D. V., & Sfenrianto (2025). Understanding POS ABC Adoption In Indonesian: A Quantitative Analysis Using Modified UTAUT [Data set]. Zenodo. https://doi.org/10.5281/zenodo.16737869
# Data: _Final_Raw_Data_to_Zenodo.xlsx
# License: CC BY 4.0 (stated on the deposit)
# Codebook: none
# Answers run 1 to 5. The two people who do not use the app gave no answers and are left out. The price and system quality blocks have two items each and are not built. The region and the free text are not used.
# The file has the wording as column headings; the item codes are ours: a prefix for the construct and the position in the block of the questionnaire.
# Item text: not shipped -- the wording in the column headings is adapted from published technology acceptance scales, with no grant found.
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
CACHE = os.path.join(ROOT, "automated_finding", "runs", "raw_cache", "eliezer_2025_pos")
FILES = {
    '_Final_Raw_Data_to_Zenodo.xlsx': ('https://zenodo.org/api/records/16737869/files/%5BFinal%5D%20Raw%20Data%20to%20Zenodo.xlsx/content',
        '12363cd927f6ca79ae66ccc46af79eb06619168f33647713af3137a064758a13'),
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
    d = pd.read_excel(raw('_Final_Raw_Data_to_Zenodo.xlsx'), sheet_name="Raw Data")
    new = {start + i: f"{p}{i + 1}" for p, start, n in [('PE', 7, 3), ('EE', 10, 3), ('FC', 13, 3), ('SI', 16, 3), ('HB', 21, 3), ('IU', 26, 4)] for i in range(n)}
    d.columns = [new.get(i, str(c).strip()) for i, c in enumerate(d.columns)]
    d = d[d["PE1"].notna()].reset_index(drop=True)
    assert len(d) == 427
    d["id"] = range(1, 428)
    d["cov_gender"] = d["Jenis Kelamin"].map({'Pria': 'male', 'Wanita': 'female', 'Laki-laki': 'male', 'Laki-Laki': 'male', 'Perempuan': 'female'})
    d["cov_age_band"] = d["Usia"]
    covs = ['cov_gender', 'cov_age_band']
    write("eliezer_2025_pos_pe", d, [f"PE{i}" for i in range(1, 4)], list(range(1, 6)), covs)
    write("eliezer_2025_pos_ee", d, [f"EE{i}" for i in range(1, 4)], list(range(1, 6)), covs)
    write("eliezer_2025_pos_fc", d, [f"FC{i}" for i in range(1, 4)], list(range(1, 6)), covs)
    write("eliezer_2025_pos_si", d, [f"SI{i}" for i in range(1, 4)], list(range(1, 6)), covs)
    write("eliezer_2025_pos_habit", d, [f"HB{i}" for i in range(1, 4)], list(range(1, 6)), covs)
    write("eliezer_2025_pos_intention_use", d, [f"IU{i}" for i in range(1, 5)], list(range(1, 6)), covs)


if __name__ == "__main__":
    main()
