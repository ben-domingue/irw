#!/usr/bin/env python3
# Source: https://doi.org/10.1371/journal.pone.0267107
# DOI: 10.1371/journal.pone.0267107
# Takagi, G., Sakamoto, K., Nihonmatsu, N., & Hagidai, M. (2022). The impact of clarifying the long-term solution picture through solution-focused interventions on positive attitude towards life. PLOS ONE, 17(5), e0267107. https://doi.org/10.1371/journal.pone.0267107
# Data: journal.pone.0267107.s001.xlsx
# License: CC BY 4.0 (stated in the article)
# Codebook: none
# 127 people assigned at random to three sets of questions, before (wave 1) and after (wave 2). cov_condition names the questions: miracle question with time (TMQ), miracle question (MQ), exception question (EQ). The written answers are not used.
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
CACHE = os.path.join(ROOT, "automated_finding", "runs", "raw_cache", "takagi_2022_solution")
FILES = {
    'journal.pone.0267107.s001.xlsx': ('https://journals.plos.org/plosone/article/file?type=supplementary&id=10.1371/journal.pone.0267107.s001',
        '8e4e3704738b771fc9845b32066a7167e7f81749af65c932c9f82bdb6aa45f05'),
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
    d = pd.read_excel(raw('journal.pone.0267107.s001.xlsx'))
    assert len(d) == 127
    d["id"] = range(1, 128)
    d["cov_condition"] = d["group"].map({1: "TMQ+MQ+EQ", 2: "MQ+EQ", 3: "EQ"})
    d["cov_age"] = d['age']
    scales = {
        'attitude': ([f"PATL{i}" for i in range(1, 26)], 1, 5),
        'building': ([f"SBI{i}" for i in range(1, 15)], 1, 5),
    }
    every = [c for v in scales.values() for c in v[0]]
    covs = ['cov_condition', 'cov_age']
    rows = []
    for w, tag in ((1, "t1"), (2, "t2")):
        x = d[["id"] + covs + [tag + c for c in every]].copy()
        x.columns = ["id"] + covs + every
        x["wave"] = w
        rows.append(x)
    d = pd.concat(rows, ignore_index=True)
    covs = ["wave"] + covs
    for name, (items, lo, hi) in scales.items():
        write("takagi_2022_solution_" + name, d, items, list(range(lo, hi + 1)), covs)


if __name__ == "__main__":
    main()
