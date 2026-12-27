#!/usr/bin/env python3
# Source: https://doi.org/10.34894/WDDQXR
# DOI: 10.34894/WDDQXR
# Mostert, T., & Hickendorff, M. (2023). Pizzas or no pizzas: An advantage of word problems in fraction arithmetic? [Data set]. DataverseNL. https://doi.org/10.34894/WDDQXR
# Data: data.zip
# License: CC BY 4.0 (CC BY 4.0 on the DataverseNL record)
# Codebook: readme in the deposit
# Students in grades 6 to 8 in the Netherlands, 485 people. Sixteen fraction and whole-number arithmetic problems, each once as a bare sum (K) and once as a word problem (C), scored 0/1, and eight questions on fraction concepts, scored 0/1.
# Item codes are the column names: operation (O add, A subtract, V multiply, D divide), number types (H whole, B fraction), then .C or .K. Subtotals, school grades and test scores are left out.
# Item text: not shipped; the test booklets are in the deposit as PDFs.
# PII: the student and class codes, test date and dyslexia are left out.
# id is the row position in the source file unless stated above; resp is as recorded unless stated above.

import hashlib
import os
import sys
import tempfile
import urllib.request
import zipfile

import pandas as pd

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from irw_validate._checks import run_qc  # noqa: E402

OUT = os.path.join(ROOT, "automated_finding", "irw_output")
CACHE = os.path.join(ROOT, "automated_finding", "runs", "raw_cache", "mostert_2023_fractions")
FILES = {
    "data.zip": ("https://dataverse.nl/api/access/datafile/380904?format=original",
        "562fe0f1fce8559aaa6d2dffbbbb89caa4fb996a1ede32c51adc865fcaf17a2b"),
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


def write(table, wide, items, allowed, covs, undo=(), top=None, floor=100):
    """Melt `items` ({source column: item code}) and write one IRW table.

    `undo` lists item codes the deposit had reverse-coded; they are returned to the answer given (top - x).
    """
    items = items if isinstance(items, dict) else {c: c for c in items}
    x = wide[list(items) + covs].rename(columns=items).copy()
    x.insert(0, "id", wide["id"])
    long = x.melt(id_vars=["id"] + covs, value_vars=list(dict.fromkeys(items.values())), var_name="item", value_name="resp")
    long["resp"] = pd.to_numeric(long["resp"], errors="coerce")
    long = long.dropna(subset=["resp"])
    bad = ~long["resp"].isin(allowed)
    if bad.any():
        print(table, "dropped", int(bad.sum()), "cells outside the scale:", sorted(long.loc[bad, "resp"].unique())[:8])
    long = long[~bad]
    long["resp"] = long["resp"].astype(int)
    if undo:
        assert set(undo) <= set(long["item"])
        long["resp"] = long["resp"].where(~long["item"].isin(undo), top - long["resp"])
    key = ["id", "item"] + (["wave"] if "wave" in covs else [])
    long = long[["id", "item", "resp"] + covs].sort_values(key)
    assert not long.duplicated(key).any()
    assert long["id"].nunique() >= floor and long["item"].nunique() == len(set(items.values()))
    fails = [c for c in run_qc(long, permitted_values=allowed) if c.status == "fail"]
    assert not fails, fails
    os.makedirs(OUT, exist_ok=True)
    long.to_csv(os.path.join(OUT, table + ".csv"), index=False)
    print(f"{table}: {long['id'].nunique()} ids, {long['item'].nunique()} items, {len(long)} rows")


def main():
    with zipfile.ZipFile(raw("data.zip")) as z:
        body = z.read(next(n for n in z.namelist() if n.endswith("DATA_WIDE.sav")))
    with tempfile.NamedTemporaryFile(suffix=".sav") as tmp:
        tmp.write(body)
        tmp.flush()
        d = pd.read_spss(tmp.name, convert_categoricals=False)
    assert len(d) == 485 and d["leerlingnummer"].is_unique
    d["id"] = range(1, 486)
    g = d["geslacht"].astype(str).str.strip().str.upper()
    d["cov_sex"], d["cov_age"], d["cov_grade"], d["cov_booklet"] = g.where(g.isin(["J", "M"])), d["leeftijd"].round(1), d["leerjaar"], d["rekentaak"].astype(str).str.strip()
    covs = ["cov_sex", "cov_age", "cov_grade", "cov_booklet"]
    kinds = ["OHH", "OBBG", "OBBN", "AHH", "ABBG", "ABBN", "VHH", "VHB", "VBH", "VBBG", "VBBN", "DHH", "DHB", "DBH", "DBBG", "DBBN"]
    write("mostert_2023_fractions", d, [f"{k}.{f}" for k in kinds for f in ("C", "K")], [0, 1], covs)
    write("mostert_2023_fraction_concepts", d, [f"Concept{i}" for i in range(1, 9)], [0, 1], covs)


if __name__ == "__main__":
    main()
