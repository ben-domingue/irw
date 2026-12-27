#!/usr/bin/env python3
# Source: https://zenodo.org/records/23423973
# DOI: 10.5281/zenodo.23423973
# Anonymous (2026). Generative AI Literacy Facets and Engagement in GenAI-Supported Learning: De-identified Data and Analysis Code [Data set]. Zenodo. https://doi.org/10.5281/zenodo.23423973
# Data: clean_data.csv
# License: CC BY 4.0 (stated on the deposit)
# Codebook: none
# Answers run 1 to 5. The deposit names no author. ATT is an attention check, the same for everybody.
# 15 later rows that repeat the whole of an earlier row are dropped.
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
CACHE = os.path.join(ROOT, "automated_finding", "runs", "raw_cache", "anonymous_2026_genai")
FILES = {
    'clean_data.csv': ('https://zenodo.org/api/records/23423973/files/clean_data.csv/content',
        'feaf8b5039afe4d8d1a6ed9df53af974b668be269fd9ff1ceb5c04cfbd222518'),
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
    d = pd.read_csv(raw('clean_data.csv'))
    assert len(d) == 560
    items = sorted(set([f"AIL{i}" for i in range(1, 9)]) | set([f"GSE{i}" for i in range(1, 5)]) | set([f"GAA{i}" for i in range(1, 5)]) | set([f"LE{i}" for i in range(1, 7)]))
    d = d[~(d.duplicated() & (d[items].nunique(axis=1) >= 3))].reset_index(drop=True)
    assert len(d) == 545
    d["id"] = range(1, 546)
    d["cov_gender"] = d["gender"].map({1: "male", 2: "female"})
    d["cov_study_year"] = d["grade"]
    covs = ['cov_gender', 'cov_study_year']
    write("anonymous_2026_genai_literacy", d, [f"AIL{i}" for i in range(1, 9)], list(range(1, 6)), covs)
    write("anonymous_2026_genai_self_efficacy", d, [f"GSE{i}" for i in range(1, 5)], list(range(1, 6)), covs)
    write("anonymous_2026_genai_anxiety", d, [f"GAA{i}" for i in range(1, 5)], list(range(1, 6)), covs)
    write("anonymous_2026_genai_engagement", d, [f"LE{i}" for i in range(1, 7)], list(range(1, 6)), covs)


if __name__ == "__main__":
    main()
