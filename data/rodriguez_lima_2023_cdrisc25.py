#!/usr/bin/env python3
# Source: https://zenodo.org/records/8172838
# DOI: 10.5281/zenodo.8172838
# Rodriguez Lima, D. R. (2023). Assessment of the Quality of Life and Resilience in Ventilated Patients with COVID-19: Findings One year After Hospital Discharge [Data set]. Zenodo. https://doi.org/10.5281/zenodo.8172838
# Data: data.xlsx
# License: CC BY 4.0 (stated on the deposit)
# Codebook: none
# 225 people ventilated for COVID-19, one year after discharge (the cohort of rodriguez_lima_2023_eq5d3l; the deposits share no person code). The headings CD-RISC 2...51 and CD-RISC 2...71 stand in the places of items 2 and 22 and are coded so. Ten people share all 25 answers with another; most of these answers are the highest step.
# Item text: not shipped -- Connor-Davidson Resilience Scale; the file has item numbers only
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
CACHE = os.path.join(ROOT, "automated_finding", "runs", "raw_cache", "rodriguez_lima_2023_cdrisc25")
FILES = {
    'data.xlsx': ('https://zenodo.org/api/records/8172838/files/QoL_COVID.xlsx/content',
        'fc09e440c889d27202a77af26dbd8434c72dcbe1ac38406d60f68a08a095b760'),
}


def raw(name):
    """Download once, check the sha256, return the local path."""
    url, sha = FILES[name]
    os.makedirs(CACHE, exist_ok=True)
    path = os.path.join(CACHE, name)
    if not os.path.exists(path):
        req = urllib.request.Request(url, headers={"User-Agent": "irw-pipeline/1.0"})
        with urllib.request.urlopen(req, timeout=1200) as r:
            body = r.read()
        assert hashlib.sha256(body).hexdigest() == sha, name + " changed at the source"
        with open(path, "wb") as fh:
            fh.write(body)
    with open(path, "rb") as fh:
        assert hashlib.sha256(fh.read()).hexdigest() == sha, name + " changed at the source"
    return path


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
    d = pd.read_excel(raw("data.xlsx"))
    assert len(d) == 225
    d["id"] = range(1, 226)
    cols = [c for c in d.columns if c.startswith("CD-RISC")]
    assert len(cols) == 25
    items = {c: f"cdrisc{i}" for i, c in enumerate(cols, 1)}
    assert all("..." in c or c == f"CD-RISC {i}" for i, c in enumerate(cols, 1))
    d["cov_age"] = d["age"]
    d["cov_sex"] = d["sex"].str.strip().str.lower()
    d["cov_education"] = d["education"]
    write("rodriguez_lima_2023_cdrisc25", d, items, [0, 1, 2, 3, 4], ["cov_age", "cov_sex", "cov_education"])


if __name__ == "__main__":
    main()
