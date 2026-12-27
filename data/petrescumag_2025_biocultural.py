#!/usr/bin/env python3
# Source: https://zenodo.org/records/11146097
# DOI: 10.5281/zenodo.11146097
# Petrescu-Mag, R. M., Rastegari, H., Hartel, T., Reti, K. O., & Petrescu, D. C. (2025). Biocultural tourist experience in Romania’s High Nature Value rural landscape: Application of an extended Theory of Planned Behavior. PLOS ONE, 20(5), e0324444. https://doi.org/10.1371/journal.pone.0324444
# Data: UBB_Quantitative_data_Biocultural_Tourism.xlsx
# License: CC BY 4.0 (stated on the deposit)
# Codebook: none
# Most headings cover several columns, so items are named by block and position in the block; the second row of the file has letters only. The knowledge questions have no key and are not built.
# Item text: not shipped -- the file has the names of the blocks only.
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
CACHE = os.path.join(ROOT, "automated_finding", "runs", "raw_cache", "petrescumag_2025_biocultural")
FILES = {
    'UBB_Quantitative_data_Biocultural_Tourism.xlsx': ('https://zenodo.org/api/records/11146097/files/UBB_Quantitative%20data_Biocultural%20Tourism.xlsx/content',
        'c28aa43ec193fd1a44cd0b2c2186e8cc55b6735d89091ed3af25c19752998d69'),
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
    d = pd.read_excel(raw('UBB_Quantitative_data_Biocultural_Tourism.xlsx'))
    d = d.iloc[1:].reset_index(drop=True)
    blocks = {"contribution": range(7, 10), "values": range(10, 18), "attitude": range(19, 28), "norm": range(28, 32), "control": range(32, 36), "intention": range(36, 40)}
    d = d.rename(columns={d.columns[k]: f"{b}_{i}" for b, ks in blocks.items() for i, k in enumerate(ks, 1)})
    for c in d.columns[7:40]:
        d[c] = pd.to_numeric(d[c], errors="coerce")
    assert len(d) == 1007
    d["id"] = range(1, 1008)
    d["cov_age"] = pd.to_numeric(d["AGE"], errors="coerce")
    d["cov_gender"] = pd.to_numeric(d["GENDER"], errors="coerce").map({1: "female", 2: "male"})
    d["cov_education"] = d["EDU"]
    covs = ['cov_age', 'cov_gender', 'cov_education']
    write("petrescumag_2025_biocultural_contribution", d, ["contribution_1", "contribution_2", "contribution_3"], list(range(1, 8)), covs)
    write("petrescumag_2025_biocultural_values", d, [f"values_{i}" for i in range(1, 9)], list(range(1, 8)), covs)
    write("petrescumag_2025_biocultural_attitude", d, [f"attitude_{i}" for i in range(1, 10)], list(range(1, 8)), covs)
    write("petrescumag_2025_biocultural_norm", d, [f"norm_{i}" for i in range(1, 5)], list(range(1, 8)), covs)
    write("petrescumag_2025_biocultural_control", d, [f"control_{i}" for i in range(1, 5)], list(range(1, 8)), covs)
    write("petrescumag_2025_biocultural_intention", d, [f"intention_{i}" for i in range(1, 5)], list(range(1, 8)), covs)


if __name__ == "__main__":
    main()
