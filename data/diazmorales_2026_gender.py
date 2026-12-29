#!/usr/bin/env python3
# Source: https://zenodo.org/records/23372824
# DOI: 10.5281/zenodo.23372824
# Díaz-Morales, J. F., Esteban-Gonzalo, S., & Romero-Suárez, M. (2026). Gender Determinism Scale in Adolescents: factorial structure and relationship with gendered personality traits and sexism [Data set]. Zenodo. https://doi.org/10.5281/zenodo.23372824
# Data: data.sav
# License: CC BY 4.0 (stated on the deposit)
# Codebook: https://zenodo.org/api/records/23372824/files/items%20scales%20spanish%20and%20english.pdf/content
# Gender determinism runs 1 (strongly disagree) to 7 (strongly agree), sexism 1 to 6, traits 1 to 5 between two opposite descriptions. All items are as given; the reversed copies and the means are not used.
# 2 later rows that repeat the whole of an earlier row are dropped.
# Item text: not shipped -- published scales with no grant found; the deposit has a PDF with the Spanish and English wording.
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
CACHE = os.path.join(ROOT, "automated_finding", "runs", "raw_cache", "diazmorales_2026_gender")
FILES = {
    'data.sav': ('https://zenodo.org/api/records/23372824/files/data.sav/content',
        '6cb6921e56a72deef7ad6d0528852e7fcff7231cc5a805a6ee42ea1df934d3d5'),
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
    d = pd.read_spss(raw('data.sav'), convert_categoricals=False)
    assert len(d) == 588
    items = sorted(set([f"gd{i}" for i in range(1, 5)]) | set([f"asd{i}" for i in range(1, 27)]) | set([f"paq{i}" for i in range(1, 25)]))
    d = d[~(d.duplicated() & (d[items].nunique(axis=1) >= 3))].reset_index(drop=True)
    assert len(d) == 586
    d["id"] = range(1, 587)
    d["cov_gender"] = d["sexo"].map({1.0: 'male', 2.0: 'female'})
    d["cov_age"] = d["edad"]
    covs = ['cov_gender', 'cov_age']
    write("diazmorales_2026_gender_determinism", d, [f"gd{i}" for i in range(1, 5)], list(range(1, 8)), covs)
    write("diazmorales_2026_gender_sexism", d, [f"asd{i}" for i in range(1, 27)], list(range(1, 7)), covs)
    write("diazmorales_2026_gender_paq", d, [f"paq{i}" for i in range(1, 25)], list(range(1, 6)), covs)


if __name__ == "__main__":
    main()
