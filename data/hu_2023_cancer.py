#!/usr/bin/env python3
# Source: https://doi.org/10.1371/journal.pone.0287320
# DOI: 10.1371/journal.pone.0287320
# Hu, Y., Chen, S., Chou, W., Chen, J., Weng, L., Tsay, P., & Tang, W. (2023). The early predictive value of frailty for health-related quality of life among elderly patients with cancer receiving curative chemotherapy. PLOS ONE, 18(8), e0287320. https://doi.org/10.1371/journal.pone.0287320
# Data: journal.pone.0287320.s001.sav
# License: CC BY 4.0 (stated in the article)
# Codebook: none
# 178 patients, at the start (wave 1) and at the second measurement (wave 2). The EORTC scale scores, the single functional tasks and the comorbidity list are not used.
# Item text: not shipped -- no labels; the QLQ-ELD14 is licensed by the EORTC.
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
CACHE = os.path.join(ROOT, "automated_finding", "runs", "raw_cache", "hu_2023_cancer")
FILES = {
    'journal.pone.0287320.s001.sav': ('https://journals.plos.org/plosone/article/file?type=supplementary&id=10.1371/journal.pone.0287320.s001',
        'a7dc2920ccec00a0b2ed101ac5eadc9c4598a18d7a56ad9123853e7f54fa7b85'),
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
    d = pd.read_spss(raw('journal.pone.0287320.s001.sav'), convert_categoricals=False)
    d = d.rename(columns={"T0EORTG10": "T0EORTC10", "T1EORTG10": "T1EORTC10", "TEORTC14": "T1EORTC14"})
    assert len(d) == 178
    d["id"] = range(1, 179)
    d["cov_sex"] = d["gender"].map({1: "male", 2: "female"})
    scales = {
        'eortc_eld14': ([f"EORTC{i}" for i in range(1, 15)], 1, 4),
    }
    every = [c for v in scales.values() for c in v[0]]
    covs = ['cov_sex']
    rows = []
    for w, tag in ((1, "T0"), (2, "T1")):
        x = d[["id"] + covs + [tag + c for c in every]].copy()
        x.columns = ["id"] + covs + every
        x["wave"] = w
        rows.append(x)
    d = pd.concat(rows, ignore_index=True)
    covs = ["wave"] + covs
    for name, (items, lo, hi) in scales.items():
        write("hu_2023_cancer_" + name, d, items, list(range(lo, hi + 1)), covs)


if __name__ == "__main__":
    main()
