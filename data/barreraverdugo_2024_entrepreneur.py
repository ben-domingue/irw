#!/usr/bin/env python3
# Source: https://zenodo.org/record/8172423
# DOI: 10.5281/zenodo.8172423
# Barrera-Verdugo, G., Cadena-Echverría, J., Durán-Sandoval, D., & Villarroel-Villarroel, A. (2024). Analysing the effect of resilience and perceived social environment on university students' intention to start sustainable ventures. PLOS ONE, 19(4), e0301178. https://doi.org/10.1371/journal.pone.0301178
# Data: Dataset.dta
# License: CC BY 4.0 (stated on the deposit)
# Codebook: none
# The two items of the social norm are too few for a table.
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
CACHE = os.path.join(ROOT, "automated_finding", "runs", "raw_cache", "barreraverdugo_2024_entrepreneur")
FILES = {
    'Dataset.dta': ('https://zenodo.org/api/records/8172423/files/Dataset.dta/content',
        'dc3bdfaf6cae94e1ac624d39e8b576d1fd07337cb1bc72c5460392f379a99255'),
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
    d = pd.read_stata(raw('Dataset.dta'), convert_categoricals=False)
    assert len(d) == 433
    d["id"] = range(1, 434)
    d["cov_sex_code"] = d["sexo"]
    d["cov_age"] = d["edad"]
    d["cov_country_code"] = d["pais"]
    covs = ['cov_sex_code', 'cov_age', 'cov_country_code']
    write("barreraverdugo_2024_entrepreneur_intention", d, [f"ie{i}" for i in range(1, 7)], list(range(1, 8)), covs)
    write("barreraverdugo_2024_entrepreneur_resilience", d, [f"res{i}" for i in range(1, 4)], list(range(1, 8)), covs)
    write("barreraverdugo_2024_entrepreneur_support", d, [f"aes{i}" for i in range(1, 4)], list(range(1, 8)), covs)


if __name__ == "__main__":
    main()
