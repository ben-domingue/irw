#!/usr/bin/env python3
# Source: https://doi.org/10.1371/journal.pone.0235192
# DOI: 10.1371/journal.pone.0235192
# Wilson, J. D., Pecker, L. H., Lanzkron, S., Bediako, S. M., Han, D., & Beach, M. C. (2020). Marijuana use and health behaviors in a US clinic sample of patients with sickle cell disease. PLOS ONE, 15(7), e0235192. https://doi.org/10.1371/journal.pone.0235192
# Data: journal.pone.0235192.s002.dta
# License: CC BY 4.0 (stated in the article)
# Codebook: none
# 307 patients of a clinic for sickle cell disease. How often they do six things to look after themselves, 0 (never) to 4 (very often).
# Item text: not shipped -- the file has item numbers only.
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
CACHE = os.path.join(ROOT, "automated_finding", "runs", "raw_cache", "wilson_2020_scdselfcare")
FILES = {
    'journal.pone.0235192.s002.dta': ('https://journals.plos.org/plosone/article/file?type=supplementary&id=10.1371/journal.pone.0235192.s002',
        'bfe8d68f13f66cf76074dd617cca95d0a7dadc6c463b2ee0c00b7bbfba10d5bf'),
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
    d = pd.read_stata(raw('journal.pone.0235192.s002.dta'), convert_categoricals=False)
    assert len(d) == 307
    d["id"] = range(1, 308)
    d["cov_male"] = d["malegender"]
    write("wilson_2020_scdselfcare", d, [f"scdselfcare{i}" for i in range(1, 7)], [0, 1, 2, 3, 4], ["cov_male"])


if __name__ == "__main__":
    main()
