#!/usr/bin/env python3
# Source: https://figshare.com/articles/dataset/Promoting_Eco-friendly_Fashion_among_Youth_Generation_in_Developing_Countries_Mixed-methods_study_on_The_Roles_of_Price_Value_Image_Customer_Fulfillment_and_Pro-environmental_Behavior_English_Transcription/17021879/3
# DOI: 10.6084/m9.figshare.17021879.v3
# Tran, K., Nguyen, T., Tran, Y., Nguyen, A., Luu, K., & Nguyen, Y. (2022). Eco-friendly fashion among generation Z: Mixed-methods study on price value image, customer fulfillment, and pro-environmental behavior. PLOS ONE, 17(8), e0272789. https://doi.org/10.1371/journal.pone.0272789
# Data: Additional_File_5_Quantitative_Data_SF.sav
# License: CC BY 4.0 (stated on the deposit)
# Codebook: none
# 1 strongly disagree to 7 strongly agree.
# Item text: not shipped -- the scales are published ones or adapted from them, with no grant found; the file has item codes only.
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
CACHE = os.path.join(ROOT, "automated_finding", "runs", "raw_cache", "tran_2022_fashion")
FILES = {
    'Additional_File_5_Quantitative_Data_SF.sav': ('https://ndownloader.figshare.com/files/31507847',
        'c66be5e2b0850e4606334b5998c4c56c01854574a81b12ecf6e83842ce71c52a'),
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
    d = pd.read_spss(raw('Additional_File_5_Quantitative_Data_SF.sav'), convert_categoricals=False)
    assert len(d) == 313
    d["id"] = range(1, 314)
    d["cov_gender"] = d["Gender"].map({1: "male", 2: "female", 3: "other"})
    d["cov_education"] = d["Education"]
    d["cov_income"] = d["Income"]
    covs = ['cov_gender', 'cov_education', 'cov_income']
    write("tran_2022_fashion_environment", d, [f"Envf_{i}" for i in range(1, 5)], list(range(1, 8)), covs)
    write("tran_2022_fashion_control", d, [f"PBC_{i}" for i in range(1, 5)], list(range(1, 8)), covs)
    write("tran_2022_fashion_fulfilment", d, [f"CF_{i}" for i in range(1, 5)], list(range(1, 8)), covs)
    write("tran_2022_fashion_price", d, [f"PVI_{i}" for i in range(1, 5)], list(range(1, 8)), covs)
    write("tran_2022_fashion_intention", d, [f"PI_{i}" for i in range(1, 4)], list(range(1, 8)), covs)
    write("tran_2022_fashion_satisfaction", d, [f"CS_{i}" for i in range(1, 5)], list(range(1, 8)), covs)
    write("tran_2022_fashion_loyalty", d, [f"CL_{i}" for i in range(1, 6)], list(range(1, 8)), covs)


if __name__ == "__main__":
    main()
