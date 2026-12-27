#!/usr/bin/env python3
# Source: https://doi.org/10.17605/OSF.IO/YMB2V
# DOI: 10.17605/OSF.IO/YMB2V
# Inman, R. A., & Moreira, P. (2021). Article: Assessing the unidimensionality of Clayton’s Environmental Identity scale using confirmatory factor analysis (CFA) and bifactor exploratory structural equation modeling (bifactor-ESEM) [Data set]. OSF. https://doi.org/10.17605/OSF.IO/YMB2V
# Data: data.csv
# License: CC BY 4.0 (stated on the deposit)
# Codebook: Study.Measures.pdf (list of measures)
# The answers are Portuguese text and are coded 1 (Discordo totalmente) to 5 (Concordo totalmente).
# Item text: not shipped -- the deposit has item codes only.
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
CACHE = os.path.join(ROOT, "automated_finding", "runs", "raw_cache", "inman_2021_environmental_identity")
FILES = {
    'data.csv': ('https://osf.io/download/pt6bj/',
        '3be6d2277f1e36588f048253827dd30e1a765037c4a48968fb4c31b14b2d7b5a'),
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
    d = pd.read_csv(raw("data.csv"), encoding="latin1")
    d["id"] = range(1, len(d) + 1)
    d["cov_study"] = d["sample"]
    d["cov_gender"] = d["GENERO"].map({"Fem": "female", "Masc": "male"})
    d["cov_age"] = d["IDADE"]
    code = {"Discordo totalmente": 1, "Discordo": 2, "Não concordo nem discordo": 3, "Concordo": 4, "Concordo totalmente": 5}
    items = [c for c in d.columns if c.startswith(("EID.", "CNS."))]
    for c in items:
        assert set(d[c].dropna()) <= set(code), c
        d[c] = d[c].map(code)
    covs = ["cov_study", "cov_gender", "cov_age"]
    write("inman_2021_environmental_identity", d, [f"EID.{i:02d}" for i in range(1, 25)], [1, 2, 3, 4, 5], covs)
    write("inman_2021_connectedness_nature", d, [f"CNS.{i:02d}" for i in range(1, 15)], [1, 2, 3, 4, 5], covs)


if __name__ == "__main__":
    main()
