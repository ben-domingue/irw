#!/usr/bin/env python3
# Source: https://doi.org/10.34810/DATA58
# DOI: 10.34810/DATA58
# Guilera Ferré, G., Barrios Cerrejón, M. T., Penelo, E., Morin, C., Steel, P., & Gómez Benito, J. (2021). Supplemental Data of: Validation of the Spanish Version of the Irrational Procrastination Scale (IPS) [Data set]. CORA. Repositori de Dades de Recerca. https://doi.org/10.34810/DATA58
# Data: Data_Spanish_Validation_of_the_IPS.xlsx
# License: CC BY 3.0 (CC BY 3.0 on the CORA. Repositori de Dades de Recerca record)
# Codebook: none
# The record's terms give the licence as Creative Commons Attribution 3.0 Spain.
# Spanish adults, 365 people. Decisional Procrastination Scale (5 items, 1-5) and Satisfaction With Life Scale (5, 1-7).
# The Irrational Procrastination Scale and the Big Five Inventory in the same file are left out: their reverse-worded items are stored already reversed and the file does not say which.
# Item text: not shipped; the file has item numbers only.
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
CACHE = os.path.join(ROOT, "automated_finding", "runs", "raw_cache", "guilera_2021_procrastination")
FILES = {
    "Data_Spanish_Validation_of_the_IPS.xlsx": ("https://dataverse.csuc.cat/api/access/datafile/633?format=original",
        "5442c50a4331029ffea42b3bbe968068dc08992c1a9472e7527d19f3ffcffeeb"),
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
    d = pd.read_excel(raw("Data_Spanish_Validation_of_the_IPS.xlsx"), sheet_name="Data")
    assert len(d) == 365
    d["id"] = range(1, 366)
    d["cov_age"], d["cov_sex"], d["cov_education"] = d["Age"], d["Sex"], d["Educational_level"]
    covs = ["cov_age", "cov_sex", "cov_education"]
    five = [1, 2, 3, 4, 5]
    write("guilera_2021_dpq", d, [f"DPQ_{i}" for i in range(1, 6)], five, covs)
    write("guilera_2021_swls", d, [f"SWLS_{i}" for i in range(1, 6)], [1, 2, 3, 4, 5, 6, 7], covs)


if __name__ == "__main__":
    main()
