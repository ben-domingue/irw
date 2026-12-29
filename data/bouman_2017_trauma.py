#!/usr/bin/env python3
# Source: https://doi.org/10.1371/journal.pone.0170047
# DOI: 10.1371/journal.pone.0170047
# Bouman, A. I. E., Hemmen, B., Evers, S. M. A. A., van de Meent, H., Ambergen, T., Vos, P. E., Brink, P. R. G., & Seelen, H. A. M. (2017). Effects of an Integrated ‘Fast Track’ Rehabilitation Service for Multi-Trauma Patients: A Non-Randomized Clinical Trial in the Netherlands. PLOS ONE, 12(1), e0170047. https://doi.org/10.1371/journal.pone.0170047
# Data: journal.pone.0170047.s002.sav
# License: CC BY 4.0 (stated in the article)
# Codebook: none
# 116 patients in a non-randomized trial, up to five times: 0, 3, 6, 9 and 12 months after the injury are wave 1 to 5. treat is 1 for the fast track service and 0 for care as usual. id numbers the patients in the order of the file.
# The wave 1 answers to the SF-36 were given later and look back on the time before the injury.
# The seven yes/no items of the SF-36 (R13 to R19) also hold a 3 in a few cells; the file gives it no meaning and it is dropped.
# The HADS is given as scored in the file (0 to 3, a high number is more distress), items H1r to H14r.
# Item text: shipped for the SF-36, in English (RAND 36-Item Health Survey 1.0, free to use with credit; the labels of the file say that R1 to R36 follow the English version). Not shipped for the FIM and the HADS, published instruments with no grant found.
# PII: none in the file.
# id is the row position in the source file unless stated above; resp is as recorded unless stated above.

import hashlib
import os
import re
import sys
import urllib.request

import pandas as pd
import re

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from irw_validate._checks import run_qc  # noqa: E402

OUT = os.path.join(ROOT, "automated_finding", "irw_output")
CACHE = os.path.join(ROOT, "automated_finding", "runs", "raw_cache", "bouman_2017_trauma")
FILES = {
    'journal.pone.0170047.s002.sav': ('https://journals.plos.org/plosone/article/file?type=supplementary&id=10.1371/journal.pone.0170047.s002',
        '508846ccd4e8366f2458fb489563e12161866ea669729223a89bf0185eef4b20'),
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
    d = pd.read_spss(raw('journal.pone.0170047.s002.sav'), convert_categoricals=False)
    assert len(d) == 580 and not d.duplicated(["ID2", "T"]).any()
    d["id"] = pd.factorize(d["ID2"])[0] + 1
    assert d["id"].nunique() == 116
    d["wave"] = d["T"].astype(int) + 1
    d["treat"] = d["Groep"].map({1: 1, 2: 0}).astype(int)
    d["cov_age"] = d["Leeft3"]
    d["cov_sex"] = d["Sex"].map({1: "male", 2: "female"})
    d["cov_education"] = d["Opleid"].map({1: "low", 2: "medium", 3: "high"})
    for c in [f"R{i}" for i in range(13, 20)]:
        d[c] = d[c].where(d[c].isin([1, 2]))
    covs = ["wave", "treat", "cov_age", "cov_sex", "cov_education"]
    fim = [c for c in d.columns if re.fullmatch(r"F[Ii][Mm]_[A-R]", c)]
    assert len(fim) == 18
    write("bouman_2017_trauma_fim", d, fim, list(range(1, 8)), covs)
    write("bouman_2017_trauma_sf36", d, [f"R{i}" for i in range(1, 37)], list(range(1, 7)), covs)
    write("bouman_2017_trauma_hads", d, [f"H{i}r" for i in range(1, 15)], list(range(0, 4)), covs)


if __name__ == "__main__":
    main()
