#!/usr/bin/env python3
# Source: https://doi.org/10.1371/journal.pone.0321791
# DOI: 10.1371/journal.pone.0321791
# Shi, G., Yu, J., Zhang, J., Zhao, J., Peng, Z., & Shang, L. (2025). Factors affecting online health information-seeking behavior in young and middle-aged patients with stroke. PLOS ONE, 20(4), e0321791. https://doi.org/10.1371/journal.pone.0321791
# Data: journal.pone.0321791.s001.xlsx
# License: CC BY 4.0 (stated in the article)
# Codebook: none
# 230 patients, 40 items.
# Item text: not shipped -- the scales are published ones or adapted from them, with no grant found; the file holds item codes only.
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
CACHE = os.path.join(ROOT, "automated_finding", "runs", "raw_cache", "shi_2025_stroke")
FILES = {
    'journal.pone.0321791.s001.xlsx': ('https://journals.plos.org/plosone/article/file?type=supplementary&id=10.1371/journal.pone.0321791.s001',
        'cbcd21ab0a9a6e0aab4f0d6afe3ec1fb2dd040f3171dc65429374198781cd269'),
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
    d = pd.read_excel(raw('journal.pone.0321791.s001.xlsx'))
    assert len(d) == 230
    d["id"] = range(1, 231)
    d["cov_age"] = d['Age']
    scales = {
        'ease': ['perceived ease of use01', 'perceived ease of use02', 'perceived ease of use03', 'perceived ease of use04'],
        'usefulness': ['perceived usefulness01', 'perceived usefulness02', 'perceived usefulness03'],
        'ehealth_literacy': ['e-health literacy01', 'e-health literacy02', 'e-health literacy03', 'e-health literacy04', 'e-health literacy05', 'e-health literacy06', 'e-health literacy07', 'e-health literacy08'],
        'self_efficacy': ['self-efficacy01', 'self-efficacy02', 'self-efficacy03'],
        'benefits': ['perceived benefits01', 'perceived benefits02', 'perceived benefits03'],
        'risk': ['perceived risk01', 'perceived risk02', 'perceived risk03'],
        'health_anxiety': ['health anxiety01', 'health anxiety02', 'health anxiety03'],
        'quality': ['information quality01', 'information quality02', 'information quality03'],
        'privacy': ['information privacy01', 'information privacy02', 'information privacy03'],
        'social_influence': ['social influence01', 'social influence02', 'social influence03'],
        'seeking': ['OHISB 01', 'OHISB 02', 'OHISB 03', 'OHISB 04'],
    }
    every = [c for v in scales.values() for c in v]
    covs = ['cov_age']
    for name, items in scales.items():
        write("shi_2025_stroke_" + name, d, items, list(range(1, 6)), covs)


if __name__ == "__main__":
    main()
