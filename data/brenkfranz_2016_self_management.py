#!/usr/bin/env python3
# Source: https://doi.org/10.5061/dryad.987j2
# DOI: 10.5061/dryad.987j2
# Brenk-Franz, K., Strauß, B., Tiesler, F., Fleischhauer, C., Ciechanowski, P., Schneider, N., & Gensichen, J. (2016). Data from: The influence of adult attachment on patient self-management in primary care [Data set]. Dryad. https://doi.org/10.5061/dryad.987j2
# Data: data.csv
# License: CC0 1.0 (stated on the deposit)
# Codebook: text file of the deposit
# 219 people aged 50 to 85 with several long-term conditions, patients of general practices in Germany, asked twice (wave 1 and 2). Answers with a decimal part (a mark between two numbers or a filled-in value) are dropped. ECR items 3, 4, 9 and 12 are stored inverted (names end in I) and are returned to the answer given. DMSQ, asked at the second wave of people with diabetes: the raw columns are used, not the copies ending in I or NN.
# Item text: not shipped -- published scales (FERUS, ECR-RD short form, DMSQ); the file has item numbers only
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
CACHE = os.path.join(ROOT, "automated_finding", "runs", "raw_cache", "brenkfranz_2016_self_management")
FILES = {
    'data.csv': ('https://zenodo.org/api/records/4937822/files/attachment and self management _engl_decimal seperator point_description translated _FT.csv/content',
        '5b616940ac890c613a4fb773ade0b1f8ecf873a2a0889a9b823f6d009cfe9c37'),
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
    d = pd.read_csv(raw("data.csv"), sep=";", encoding="latin1")
    assert len(d) == 219
    d["id"] = range(1, 220)
    d["cov_age"] = pd.to_numeric(d["T1_SD01_AGE"], errors="coerce").astype("Int64")
    d["cov_sex_code"] = pd.to_numeric(d["T1_SD02_SEX"], errors="coerce").astype("Int64")
    covs = ["cov_age", "cov_sex_code"]
    ferus = [f"FERUS{i:02d}" for i in range(1, 27)]
    ecr = [f"ECR{i:02d}" + ("I" if i in (3, 4, 9, 12) else "") for i in range(1, 13)]
    both = pd.concat([d[["id"] + covs + [f"T{w}_{c}" for c in ferus + ecr]].rename(columns=lambda c: c[3:] if c.startswith(f"T{w}_") else c).assign(wave=w) for w in (1, 2)])
    write("brenkfranz_2016_ferus", both, ferus, [1, 2, 3, 4, 5], ["wave"] + covs)
    write("brenkfranz_2016_ecr", both, {c: c.rstrip("I") for c in ecr}, [1, 2, 3, 4, 5, 6, 7], ["wave"] + covs, undo=("ECR03", "ECR04", "ECR09", "ECR12"), top=8)
    write("brenkfranz_2016_dmsq", d, [f"DMSQ{i:02d}" for i in range(1, 17)], [0, 1, 2, 3], covs)


if __name__ == "__main__":
    main()
