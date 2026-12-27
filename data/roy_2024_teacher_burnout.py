#!/usr/bin/env python3
# Source: https://zenodo.org/records/13766822
# DOI: 10.5281/zenodo.13766822
# Roy, B. (2024). Teacher Burnout [Data set]. Zenodo. https://doi.org/10.5281/zenodo.13766822
# Data: data.sav
# License: CC BY 4.0 (stated on the deposit)
# Codebook: variable and value labels of the data file
# 242 teachers of non-government secondary schools in Bangladesh. Burnout items run from 0 to 6; four typing errors (C11 44 three times, C15 22) are dropped. In the block on effects 1 is strongly agree and 5 strongly disagree, as in the file.
# Item text: shipped for the block on effects (variable and value labels). Not shipped for the Maslach Burnout Inventory, which has codes only
# PII: none in the file.
# id is the row position in the source file unless stated above; resp is as recorded unless stated above.

import hashlib
import os
import sys
import urllib.request

import pandas as pd
import pyreadstat

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from irw_validate._checks import run_qc  # noqa: E402

OUT = os.path.join(ROOT, "automated_finding", "irw_output")
CACHE = os.path.join(ROOT, "automated_finding", "runs", "raw_cache", "roy_2024_teacher_burnout")
FILES = {
    'data.sav': ('https://zenodo.org/api/records/13766822/files/Burnout.sav/content',
        '627062f19c879240559fd46ca938de3edcd5b857849d3b05ecc7ffce3604689c'),
}

def sav(path):
    x, m = pyreadstat.read_sav(path)
    return x, m.variable_value_labels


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
    d, lab = sav(raw("data.sav"))
    assert len(d) == 242
    d["id"] = range(1, 243)
    d["cov_age"] = d["Age"]
    d["cov_gender"] = d["Gender"].map(lab["Gender"])
    write("roy_2024_teacher_mbi", d, [f"C{i}" for i in range(1, 23)], [0, 1, 2, 3, 4, 5, 6], ["cov_age", "cov_gender"])
    write("roy_2024_burnout_effects", d, [f"E{i}" for i in range(1, 9)], [1, 2, 3, 4, 5], ["cov_age", "cov_gender"])


if __name__ == "__main__":
    main()
