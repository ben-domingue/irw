#!/usr/bin/env python3
# Source: https://zenodo.org/records/24694413
# DOI: 10.5281/zenodo.24694413
# Lee, D., Kim, K., Oh, S.-Y., & Jin, H. (2026). Interpreting Scores on the Brown (1980) Cloze Test and LexTALE Against Test-Derived CEFR Reference Bands [Data set]. Zenodo. https://doi.org/10.5281/zenodo.24694413
# Data: BCT80_LexTALE_OSF_data.xlsx
# License: CC BY 4.0 (stated on the deposit)
# Codebook: https://zenodo.org/api/records/24694413/files/material(Zenodo).pdf/content
# Korean learners of English, 200 people. Brown (1980) cloze test, 50 blanks, 0/1 by exact-word scoring; LexTALE, 60 yes/no word decisions, 0/1 correct.
# Self-assessment against CEFR can-do statements, 11 listening (LQ) and 11 reading (RQ) items, 1-5.
# The deposit also scores the same cloze answers by acceptable words; that second scoring is left out.
# The three files each number their items Q1 on, so the cloze and LexTALE codes repeat across tables.
# Item text: not shipped -- the cloze passage, LexTALE and the CEFR statements belong to others; LexTALE words are in the workbook's LexTALE_key sheet and the statements in material(Zenodo).pdf.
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
CACHE = os.path.join(ROOT, "automated_finding", "runs", "raw_cache", "lee_2026_cloze_lextale")
FILES = {
    'BCT80_LexTALE_OSF_data.xlsx': ('https://zenodo.org/api/records/24694413/files/BCT80_LexTALE_OSF_data.xlsx/content',
        '3853bc2c5d4b235e7a1452712ea1216e2a92e113a3ae3014d60f0bdfaa6bb8d7'),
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
    x = pd.ExcelFile(raw("BCT80_LexTALE_OSF_data.xlsx"))
    p = x.parse("data")
    assert len(p) == 200 and p["id"].is_unique
    p["cov_age"] = p["age"]
    p["cov_gender"] = p["gender"].map({"F": "female", "M": "male"})
    p["cov_age_of_acquisition"] = p["AoA"]
    p["cov_proficiency_test"] = p["test"]
    covs = ["cov_age", "cov_gender", "cov_age_of_acquisition", "cov_proficiency_test"]


    def sheet(name):
        s = x.parse(name).merge(p[["id"] + covs], on="id", validate="1:1")
        assert len(s) == 200
        return s


    ex = sheet("BCT80_EX_items")
    assert (ex[[f"Q{i}" for i in range(1, 51)]].sum(axis=1).to_numpy() == p["ex"].to_numpy()).all()
    write("lee_2026_brown_cloze", ex, [f"Q{i}" for i in range(1, 51)], [0, 1], covs)
    write("lee_2026_lextale", sheet("LexTALE_items"), [f"Q{i}" for i in range(1, 61)], [0, 1], covs)
    write("lee_2026_cefr_self_assessment", sheet("CEFR_self_assessment"),
          [f"LQ{i}" for i in range(1, 12)] + [f"RQ{i}" for i in range(1, 12)], [1, 2, 3, 4, 5], covs)


if __name__ == "__main__":
    main()
