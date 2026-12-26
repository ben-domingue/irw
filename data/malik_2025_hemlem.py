#!/usr/bin/env python3
# Source: https://journals.plos.org/plosone/article?id=10.1371/journal.pone.0337641
# DOI: 10.1371/journal.pone.0337641
# Malik, K. A., Fahim, A., Anjum, A., Khalid, S., Malik, S., & Sethi, A. (2025). Contextual validation of HEMLEM tool used for measuring clinical micro-learning environments. PLOS One, 20(12), e0337641. https://doi.org/10.1371/journal.pone.0337641
# Data: pone.0337641.s004.xlsx
# License: CC BY 4.0 (stated on the deposit)
# Codebook: none
# Medical and dental students in Pakistan, 628 people. Revised HEMLEM, 12 items on the clinical learning environment.
# resp is 1 strongly disagree to 5 strongly agree. The file holds the answers in words, and its own key runs the other way (1 strongly agree).
# Item codes HEMLEM1-12 follow the column order. Five key rows above the data are not read.
# Item text: not shipped -- the column headers hold the wording of a published third-party questionnaire; rights were not checked.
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
CACHE = os.path.join(ROOT, "automated_finding", "runs", "raw_cache", "malik_2025_hemlem")
FILES = {
    'pone.0337641.s004.xlsx': ('https://ndownloader.figshare.com/files/60272342',
        '8e85709a5d7aac6746f61321621a30e265bf1c094303647b778bf1bd0b227a7c'),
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
    d = pd.read_excel(raw("pone.0337641.s004.xlsx"))
    d = d[d["Sr No"].notna()].copy()
    assert len(d) == 628
    d["id"] = range(1, 629)
    d["cov_gender"] = pd.to_numeric(d["GENDER"]).map({1: "female", 2: "male"})
    d["cov_program"] = pd.to_numeric(d["MBBS/BDS"]).map({1: "medical", 2: "dental"})
    cols = list(d.columns[5:17])
    assert len(cols) == 12 and cols[0].startswith("This placement had a welcoming")
    scale = {"strongly disagree": 1, "disagree": 2, "neutral": 3, "agree": 4, "strongly agree": 5}
    for c in cols:
        s = d[c].str.strip().str.lower()
        assert set(s.dropna()) <= set(scale), set(s) - set(scale)
        d[c] = s.map(scale)
    write("malik_2025_hemlem", d, {c: f"HEMLEM{i}" for i, c in enumerate(cols, 1)}, [1, 2, 3, 4, 5], ["cov_gender", "cov_program"])


if __name__ == "__main__":
    main()
