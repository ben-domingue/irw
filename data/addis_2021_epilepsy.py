#!/usr/bin/env python3
# Source: https://doi.org/10.1371/journal.pone.0257942
# DOI: 10.1371/journal.pone.0257942
# Addis, B., Wolde, M., Minyihun, A., & Aschalew, A. Y. (2021). Prevalence of depression and associated factors among patients with epilepsy at the University of Gondar Comprehensive Specialized Hospital, Northwest Ethiopia, 2019. PLOS ONE, 16(10), e0257942. https://doi.org/10.1371/journal.pone.0257942
# Data: journal.pone.0257942.s001.dta
# License: CC BY 4.0 (stated in the article)
# Codebook: none
# 370 patients. The answers as recorded are used, not the authors' rescaled or yes/no versions; items worded the other way round are not turned around.
# QOLIE-31: the 0-100 rating of overall health is left out. The first item is 1-10, the others have 3 to 6 answers.
# First stigma item: the file has 0, 1, 2 where the other 14 have 1, 2, 3; one is added.
# Medication adherence: items 1 to 7 are yes (1) or no (2), item 8 has four answers. Item names are those of the file, cut off by Stata.
# Item text: not shipped -- published instruments (HADS, QOLIE-31, Kilifi stigma scale, Morisky scale) with no grant found; the file has short item names.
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
CACHE = os.path.join(ROOT, "automated_finding", "runs", "raw_cache", "addis_2021_epilepsy")
FILES = {
    'journal.pone.0257942.s001.dta': ('https://journals.plos.org/plosone/article/file?type=supplementary&id=10.1371/journal.pone.0257942.s001',
        '77e7e3449b42ee423948911dc7c716aebbb38b49909887618040cd20d881dbce'),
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
    d = pd.read_stata(raw('journal.pone.0257942.s001.dta'), convert_categoricals=False)
    assert len(d) == 370
    d["id"] = range(1, 371)
    d["cov_age"] = d["N103Age"]
    covs = ["cov_age"]
    cols = list(d.columns)
    def block(a, b):
        return cols[cols.index(a):cols.index(b) + 1]
    d["feeldifferentfromother"] += 1
    write("addis_2021_epilepsy_stigma", d, block("feeldifferentfromother", "N15doyoufeelotherpeopletreatasan"), [1, 2, 3], covs)
    write("addis_2021_epilepsy_adherence", d, block("forgettotakedrug", "N8frequencyofdifficultyofremembe"), [1, 2, 3, 4], covs)
    write("addis_2021_epilepsy_hads", d, block("N1Ifeeltenseorwoundup", "N7IcanenjoyonagoodbookorradioTV"), [0, 1, 2, 3], covs)
    qolie = [c for c in block("N1qualityoflife", "N323embrassmentduetoseizure") if c != "N31yourhealthstate"]
    assert len(qolie) == 30
    write("addis_2021_epilepsy_qolie31", d, qolie, list(range(1, 11)), covs)


if __name__ == "__main__":
    main()
