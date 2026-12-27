#!/usr/bin/env python3
# Source: https://zenodo.org/records/10067398
# DOI: 10.5281/zenodo.10067398
# Stano, F., Pellicciari, L., La Porta, F., Piscitelli, D., Angilecchia, D., Signorelli, M., Giovannico, G., Pournajaf, S., & Caselli, S. (2024). Rasch analysis of the forgotten joint score in patients with total hip arthroplasty. Journal of Rehabilitation Medicine, 56, jrm15774. https://doi.org/10.2340/jrm.v56.15774
# Data: Dataset_FJS_upload.xlsx
# License: CC BY 4.0 (stated on the deposit)
# Codebook: https://zenodo.org/api/records/10067398/files/Dataset%20FJS_upload.xlsx/content
# 111 patients, 12 items, 1-5 as stored. One patient number appears on two rows with different answers, so the id is the row.
# The deposit does not say what the numbers mean.
# Item text: not shipped -- the file has item numbers only; the Forgotten Joint Score is a licensed instrument.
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
CACHE = os.path.join(ROOT, "automated_finding", "runs", "raw_cache", "stano_2024_fjs")
FILES = {
    'Dataset_FJS_upload.xlsx': ('https://zenodo.org/api/records/10067398/files/Dataset%20FJS_upload.xlsx/content',
        '6c08251d529adcf5419cbc8ea40541d20efb29d2483bc3e614c3a73d3ce2e8b9'),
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
    d = pd.read_excel(raw('Dataset_FJS_upload.xlsx'), sheet_name='Data')
    assert len(d) == 111
    d["id"] = range(1, 112)
    d["cov_gender"] = d["PF1_Gender"].map({0: "male", 1: "female"})
    d["cov_age"] = d["PF2_Age"].map({0: "under 61", 1: "61 or over"})
    scales = {
        'hip': ['FJS01', 'FJS02', 'FJS03', 'FJS04', 'FJS05', 'FJS06', 'FJS07', 'FJS08', 'FJS09', 'FJS10', 'FJS11', 'FJS12'],
    }
    every = [c for v in scales.values() for c in v]
    covs = ['cov_gender', 'cov_age']
    for name, items in scales.items():
        write("stano_2024_fjs_" + name, d, items, list(range(1, 6)), covs)


if __name__ == "__main__":
    main()
