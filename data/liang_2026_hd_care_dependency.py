#!/usr/bin/env python3
# Source: https://journals.plos.org/plosone/article?id=10.1371/journal.pone.0358118
# DOI: 10.1371/journal.pone.0358118
# Liang, C., Niu, H., & Xue, L. (2026). Development and preliminary psychometric evaluation of the hemodialysis patient care dependency scale (HD-CDS). PLOS One, 21(9), e0358118. https://doi.org/10.1371/journal.pone.0358118
# Data: pone.0358118.s001.xlsx
# License: CC BY 4.0 (stated on the deposit)
# Codebook: https://journals.plos.org/plosone/article/file?type=supplementary&id=10.1371/journal.pone.0358118.s002
# Hemodialysis patients in China, 395 people. Hemodialysis Patient Care Dependency Scale (HD-CDS), 17 items in three dimensions, 0-4.
# Item numbers are those of the file; the subtotals named Item 1, 2 and 3 are left out. Many patients are fully independent, so identical rows are common and are not flagged.
# The Barthel Index is deposited as a total and is left out.
# Item text: shipped -- English wording and scoring criteria from the article's S2 File (CC BY 4.0), by item number. The scale was used in Chinese.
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
CACHE = os.path.join(ROOT, "automated_finding", "runs", "raw_cache", "liang_2026_hd_care_dependency")
FILES = {
    'pone.0358118.s001.xlsx': ('https://ndownloader.figshare.com/files/68658840',
        'eb67b9d42458e6ff2703dba25fc3806ae5ed341fc1c9b15796a6546333644a2e'),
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
    d = pd.read_excel(raw("pone.0358118.s001.xlsx"))
    assert len(d) == 395
    d["id"] = range(1, 396)
    d["cov_age"] = d["Age（Years）"]
    d["cov_gender"] = d["Gender（1=Female，2=Male）"].map({1: "female", 2: "male"})
    d["cov_education"] = d["Education"].str.strip().str.lower()
    items = {c: c.replace(" ", "_") for c in d.columns if c.startswith("Item ") and "." in c}
    assert len(items) == 17
    write("liang_2026_hd_care_dependency", d, items, [0, 1, 2, 3, 4], ["cov_age", "cov_gender", "cov_education"])


if __name__ == "__main__":
    main()
