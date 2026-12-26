#!/usr/bin/env python3
# Source: https://zenodo.org/records/14561346
# DOI: 10.5281/zenodo.14561346
# Matarrelli, B., Lippolis, M., & Brattico, E. (2024). Italian Children's Hope Scale DATASET [Data set]. Zenodo. https://doi.org/10.5281/zenodo.14561346
# Data: DATASET_CHS.xlsx
# License: CC BY 4.0 (stated on the deposit)
# Codebook: none
# Italian children aged 10 to 14, 315 people, tested twice. Children's Hope Scale, 6 items, 1-6; wave 1 is pre, wave 2 is post.
# Item text: not shipped -- item numbers only; needs the Italian Children's Hope Scale.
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
CACHE = os.path.join(ROOT, "automated_finding", "runs", "raw_cache", "matarrelli_2024_childrens_hope")
FILES = {
    'DATASET_CHS.xlsx': ('https://zenodo.org/api/records/14561346/files/DATASET_CHS.xlsx/content',
        '84aa3cf2c076ccddb477ac0cd0c5b0682bfb866bfae8fce788cb12b8b93bb475'),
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
    d = pd.read_excel(raw("DATASET_CHS.xlsx"))
    assert len(d) == 315
    d["id"] = range(1, 316)
    d["cov_age"] = d["Age"]
    d["cov_gender"] = d["Gender"]
    d["cov_ses"] = d["SES_cat"].map({"Basso": "low", "Medio": "middle", "Alto": "high"})
    covs = ["cov_gender", "cov_age", "cov_ses"]
    parts = []
    for w, s in ((1, "pre"), (2, "post")):
        x = d[["id"] + covs + [f"item{i}_{s}" for i in range(1, 7)]].rename(columns={f"item{i}_{s}": f"item{i}" for i in range(1, 7)})
        x["wave"] = w
        parts.append(x)
    write("matarrelli_2024_childrens_hope", pd.concat(parts, ignore_index=True), [f"item{i}" for i in range(1, 7)], [1, 2, 3, 4, 5, 6], ["wave"] + covs)


if __name__ == "__main__":
    main()
