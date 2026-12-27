#!/usr/bin/env python3
# Source: https://zenodo.org/records/17853723
# DOI: 10.5281/zenodo.17853723
# Nghia, N. C., Duy, P. K., & Truong-Dinh, B. Q. (2026). From image to trust: Cross-national pathways to brand evangelism in hospitality sector. PLOS ONE, 21(5), e0350418. https://doi.org/10.1371/journal.pone.0350418
# Data: Dataset.csv
# License: CC BY 4.0 (stated on the deposit)
# Codebook: none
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
CACHE = os.path.join(ROOT, "automated_finding", "runs", "raw_cache", "nghia_2026_hotel")
FILES = {
    'Dataset.csv': ('https://zenodo.org/api/records/17853723/files/Dataset.csv/content',
        'b80ba0b017a337847806993aa02be376534af0b8b36c38bfc035ac0e1569ca30'),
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
    d = pd.read_csv(raw('Dataset.csv'))
    assert len(d) == 428
    d["id"] = range(1, 429)
    d["cov_gender_code"] = d["Gender"]
    d["cov_age"] = d["Age"]
    d["cov_education"] = d["Education"]
    d["cov_country"] = d["Country"]
    covs = ['cov_gender_code', 'cov_age', 'cov_education', 'cov_country']
    write("nghia_2026_hotel_competence", d, [f"DC{i}" for i in range(1, 6)], list(range(1, 8)), covs)
    write("nghia_2026_hotel_assistance", d, [f"PA{i}" for i in range(1, 5)], list(range(1, 8)), covs)
    write("nghia_2026_hotel_relationship", d, [f"RB{i}" for i in range(1, 5)], list(range(1, 8)), covs)
    write("nghia_2026_hotel_image", d, [f"BI{i}" for i in range(1, 6)], list(range(1, 8)), covs)
    write("nghia_2026_hotel_trust", d, [f"CT{i}" for i in range(1, 5)], list(range(1, 8)), covs)
    write("nghia_2026_hotel_evangelism", d, [f"BE{i}" for i in range(1, 5)], list(range(1, 8)), covs)
    write("nghia_2026_hotel_csr", d, [f"CSR{i}" for i in range(1, 9)], list(range(1, 8)), covs)


if __name__ == "__main__":
    main()
