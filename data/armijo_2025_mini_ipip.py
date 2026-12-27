#!/usr/bin/env python3
# Source: https://doi.org/10.6084/m9.figshare.28182197
# DOI: 10.6084/m9.figshare.28182197
# Armijo, I. (2025). Balanced profiles: the role of cognitive and non-cognitive competencies in Chilean higher education academic achievement. Discover Education, 4(1), 302. https://doi.org/10.1007/s44217-025-00546-y
# Data: data_dtp_armijo.csv
# License: CC BY 4.0 (stated on the deposit)
# Codebook: none
# Students at four higher education institutions in Chile, 1,097 people. Big Five personality, 20 items (IPIP), 1-5.
# Items whose code ends in i are stored reversed (they agree in sign with the rest of their trait, and trait totals are plain sums) and are returned to the answer given.
# The other tests are totals only. Family support and expectation items have codes but no description in the deposit, and are left out.
# Item text: shipped (public domain English Mini-IPIP in its published order, checked on the responses; the Spanish wording is not in the deposit).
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
CACHE = os.path.join(ROOT, "automated_finding", "runs", "raw_cache", "armijo_2025_mini_ipip")
FILES = {
    'data_dtp_armijo.csv': ('https://ndownloader.figshare.com/files/51592592',
        '2ffb2293cad82ffcb15a8325d9eacbe53d51f44a6a1387c8a5282651d4233d03'),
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
    d = pd.read_csv(raw("data_dtp_armijo.csv"), sep=";", decimal=",")
    assert len(d) == 1097
    d["id"] = range(1, 1098)
    d["cov_gender"] = d["sex"].map({"F": "female", "M": "male", "NB": "non-binary"})
    d["cov_institution_type"] = d["TipoIES"].map({"IP": "professional institute", "U": "university"})
    items = [c for c in d.columns if c.startswith("ipip.")]
    assert len(items) == 20
    write("armijo_2025_mini_ipip", d, items, [1, 2, 3, 4, 5], ["cov_gender", "cov_institution_type"],
          undo=[c for c in items if c.endswith("i")], top=6)


if __name__ == "__main__":
    main()
