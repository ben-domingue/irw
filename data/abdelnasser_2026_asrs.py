#!/usr/bin/env python3
# Source: https://doi.org/10.6084/m9.figshare.35392285
# DOI: 10.6084/m9.figshare.35392285
# Abdelnasser, A. (2026). Academic Use of Generative Artificial Intelligence and Positive Attention-Deficit/Hyperactivity Disorder Screening Among Healthcare Students [Data set]. figshare. https://doi.org/10.6084/m9.figshare.35392285
# Data: GenAI_ADHD_Data_FINAL.sav
# License: CC BY 4.0 (stated on the deposit)
# Codebook: https://ndownloader.figshare.com/files/72763180
# Healthcare students in Saudi Arabia without a prior diagnosis, 434 people. Adult ADHD Self-Report Scale (ASRS v1.1), 18 items, 0-4.
# Items are ASRS1-18, from the item number in each variable label.
# Item text: not shipped -- the labels and the deposit's questionnaire hold the wording, but the 18-question ASRS is under New York University and Harvard
# copyright and needs permission.
# PII: none; the time stamp and free-text answers are not carried over.
# id is the row position in the source file unless stated above; resp is as recorded unless stated above.

import hashlib
import os
import sys
import urllib.request

import pandas as pd
import pyreadstat
import re

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from irw_validate._checks import run_qc  # noqa: E402

OUT = os.path.join(ROOT, "automated_finding", "irw_output")
CACHE = os.path.join(ROOT, "automated_finding", "runs", "raw_cache", "abdelnasser_2026_asrs")
FILES = {
    'GenAI_ADHD_Data_FINAL.sav': ('https://ndownloader.figshare.com/files/72763153',
        '56db9f4e13316fe77306a119d4f4e08158158f3e8d5492613c7dbcdca83454f2'),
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
    d, meta = pyreadstat.read_sav(raw("GenAI_ADHD_Data_FINAL.sav"))
    assert len(d) == 434
    d["id"] = range(1, 435)
    d["cov_age"] = d["Age"]
    items = {}
    for c, label in meta.column_names_to_labels.items():
        m = re.search(r"ASRS item (\d+):", label or "")
        if m:
            items[c] = "ASRS" + m.group(1)
    assert sorted(items.values()) == sorted(f"ASRS{i}" for i in range(1, 19))
    write("abdelnasser_2026_asrs", d, items, [0, 1, 2, 3, 4], ["cov_age"])


if __name__ == "__main__":
    main()
