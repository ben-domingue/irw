#!/usr/bin/env python3
# Source: https://doi.org/10.1371/journal.pone.0261869
# DOI: 10.1371/journal.pone.0261869
# Akther, T., & Nur, T. (2022). A model of factors influencing COVID-19 vaccine acceptance: A synthesis of the theory of reasoned action, conspiracy theory belief, awareness, perceived usefulness, and perceived ease of use. PLOS ONE, 17(1), e0261869. https://doi.org/10.1371/journal.pone.0261869
# Data: journal.pone.0261869.s001.csv
# License: CC BY 4.0 (stated in the article)
# Codebook: none
# 351 students. Each heading is a code and the statement; the code is the item. University, place and health condition are not used.
# Item text: shipped for conspiracy (the column headings; the original scale is CC BY). Not shipped for the other scales, adapted from published ones with no grant found; the wording is in the column headings.
# PII: none in the file.
# id is the row position in the source file unless stated above; resp is as recorded unless stated above.

import hashlib
import os
import sys
import urllib.request

import pandas as pd
import re

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from irw_validate._checks import run_qc  # noqa: E402

OUT = os.path.join(ROOT, "automated_finding", "irw_output")
CACHE = os.path.join(ROOT, "automated_finding", "runs", "raw_cache", "akther_2022_vaccine")
FILES = {
    'journal.pone.0261869.s001.csv': ('https://journals.plos.org/plosone/article/file?type=supplementary&id=10.1371/journal.pone.0261869.s001',
        '99856409c0099129b98dacd7f7a2e81d19802a979682776dedf4130193351b1a'),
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
    d = pd.read_csv(raw('journal.pone.0261869.s001.csv'), encoding='cp1252')
    d = d.rename(columns={c: str(c).strip().split(":")[0] for c in d.columns if re.match(r"\s*[A-Z]{2}\d:", str(c))})
    assert len(d) == 351
    d["id"] = range(1, 352)
    d["cov_gender"] = d["Gender"].str.lower()
    d["cov_age"] = d["Age"]
    scales = {
        'conspiracy': [f"BC{i}" for i in range(1, 8)],
        'awareness': [f"AW{i}" for i in range(1, 6)],
        'usefulness': [f"PU{i}" for i in range(1, 4)],
        'ease': [f"EU{i}" for i in range(1, 4)],
        'attitude': [f"AB{i}" for i in range(1, 4)],
        'norms': [f"SN{i}" for i in range(1, 6)],
    }
    every = [c for v in scales.values() for c in v]
    d["cov_repeated_row"] = repeated(d, every)
    covs = ['cov_gender', 'cov_age', 'cov_repeated_row']
    for name, items in scales.items():
        write("akther_2022_vaccine_" + name, d, items, list(range(1, 6)), covs)


if __name__ == "__main__":
    main()
