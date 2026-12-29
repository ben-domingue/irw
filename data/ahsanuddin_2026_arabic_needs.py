#!/usr/bin/env python3
# Source: https://zenodo.org/records/25311384
# DOI: 10.5281/zenodo.25311384
# Ahsanuddin, M., Basid, A., Thoriq, M. A., Hassan, A. R. T. S., & Ahsan, N. A. M. (2026). Learner Needs for Gamified Multimedia in Arabic Vocabulary Learning among Upper Primary Pupils in Indonesian Madrasah Ibtidaiyah [Data set]. Zenodo.
# Data: Supplementary anonymised dataset.xlsx, sheet "data"
# License: CC BY 4.0 (Zenodo record)
# Codebook: the workbook's "codebook" sheet, with the Indonesian wording of every item
# Upper primary pupils in Indonesian Islamic schools, 210 people. Q1-30, needs questionnaire, 1-4.
# Two later rows (22, 23) repeat the varied answers of row 21 and carry cov_repeated_row = 1. The school code is left out.
# Item text: shipped (Indonesian wording from the codebook sheet, tied to Q1-30 there)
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
CACHE = os.path.join(ROOT, "automated_finding", "runs", "raw_cache", "ahsanuddin_2026_arabic_needs")
FILES = {
    "supplementary_anonymised_dataset.xlsx": ("https://zenodo.org/api/records/25311384/files/Supplementary%20anonymised%20dataset.xlsx/content",
        "691b2dda4c9d882b94fa2e2f8da5e92c8ee5f4d9cd477fbcc7109b8dfe12a0c9"),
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
    d = pd.read_excel(raw("supplementary_anonymised_dataset.xlsx"), sheet_name="data")
    assert len(d) == 210 and d["ID"].tolist() == list(range(1, 211))
    d["id"] = d["ID"]
    d["cov_gender"] = d["Gender"].str.lower()
    q = [f"Q{i}" for i in range(1, 31)]
    d["cov_repeated_row"] = repeated(d, q)
    assert d.loc[d["cov_repeated_row"] == 1, "id"].tolist() == [22, 23]
    write("ahsanuddin_2026_arabic_needs", d, q, [1, 2, 3, 4], ["cov_gender", "cov_repeated_row"])


if __name__ == "__main__":
    main()
