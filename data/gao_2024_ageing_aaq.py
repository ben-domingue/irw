#!/usr/bin/env python3
# Source: https://doi.org/10.6084/m9.figshare.26700232.v1
# DOI: 10.6084/m9.figshare.26700232.v1
# Gao, L., Laidlaw, K., & Wang, D. (2024). Additional file 2 of A brief version of the Attitudes to Ageing Questionnaire for older Chinese adults: development and psychometric evaluation [Data set]. figshare. https://doi.org/10.6084/m9.figshare.26700232.v1
# Data: S2.xlsx, S3.xlsx, S5.xlsx
# License: CC BY 4.0 (stated on the deposit)
# Codebook: the paper
# Three samples of older adults in China: additional files 2 (713), 3 (200) and 5 (519) of the paper. The Attitudes to Ageing Questionnaire items were partly dropped in the first two samples; the item number is that of the 24-item questionnaire. Answers in words are given as 1 (strongly disagree) to 5 (strongly agree). ids run on across the samples. The three-word version of the depression scale in sample 1 is given as 1 to 3, the four-word versions in sample 2 as 0 to 3.
# Item text: not shipped -- the files have item codes only; published scales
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
CACHE = os.path.join(ROOT, "automated_finding", "runs", "raw_cache", "gao_2024_ageing_aaq")
FILES = {
    'S2.xlsx': ('https://ndownloader.figshare.com/files/48542284',
        '87c455d0ab879066e9bc569b6b1d7023e058b5cbe2c37c7bcef09ee7f402cefb'),
    'S3.xlsx': ('https://ndownloader.figshare.com/files/48542287',
        'dc8f83879a468fada5ec906bf595cc414a452324701b2fca51166b57864bafc2'),
    'S5.xlsx': ('https://ndownloader.figshare.com/files/48542293',
        '68754b03849c74c57aa6f14fc4229f14b5702787d856b40295bf09dd34019ff5'),
}

AAQ = {"strongly disagree": 1, "disagree": 2, "uncertain": 3, "neutral": 3, "neither agree nor disagree": 3, "agree": 4, "strongly agree": 5}
CESD9 = {"hardly ever or never": 1, "hardly ever": 1, "sometimes": 2, "always": 3}
CESD10 = {"hardly ever or never": 0, "occasionally": 1, "often": 2, "always": 3}
GAD = {"not at all": 0, "occasionally": 1, "often": 2, "nearly every day": 3}


def raw(name):
    """Download once, check the sha256, return the local path."""
    url, sha = FILES[name]
    os.makedirs(CACHE, exist_ok=True)
    path = os.path.join(CACHE, name)
    if not os.path.exists(path):
        req = urllib.request.Request(url, headers={"User-Agent": "irw-pipeline/1.0"})
        with urllib.request.urlopen(req, timeout=1200) as r:
            body = r.read()
        assert hashlib.sha256(body).hexdigest() == sha, name + " changed at the source"
        with open(path, "wb") as fh:
            fh.write(body)
    with open(path, "rb") as fh:
        assert hashlib.sha256(fh.read()).hexdigest() == sha, name + " changed at the source"
    return path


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
    parts, n = [], 0
    for f, study, size in (("S2.xlsx", "sample 1", 713), ("S3.xlsx", "sample 2", 200), ("S5.xlsx", "sample 3", 519)):
        x = pd.read_excel(raw(f))
        assert len(x) == size
        x["id"] = range(n + 1, n + size + 1)
        n += size
        x["cov_study"] = study
        parts.append(x)
    d = pd.concat(parts, ignore_index=True)
    d["cov_gender"], d["cov_age"], d["cov_education"] = d["gender"], pd.to_numeric(d["age_year"], errors="coerce"), d["education"]
    covs = ["cov_study", "cov_gender", "cov_age", "cov_education"]
    words = lambda s, m: s.map(lambda v: m[str(v).strip().lower()] if pd.notna(v) and str(v).strip() else None)
    aaq = [f"aaq_{i}" for i in range(1, 25)]
    for c in aaq:
        d[c] = words(d[c], AAQ)
    write("gao_2024_ageing_aaq", d, aaq, [1, 2, 3, 4, 5], covs)
    c9, c10, g7 = [f"cesd_{i}" for i in range(1, 10)], [f"cesd10_{i}" for i in range(1, 11)], [f"gad7_{i}" for i in range(1, 8)]
    for c in c9:
        d[c] = words(d[c], CESD9)
    for c in c10:
        d[c] = words(d[c], CESD10)
    for c in g7:
        d[c] = words(d[c], GAD)
    own = covs[1:]
    write("gao_2024_ageing_cesd9", d, c9, [1, 2, 3], own)
    write("gao_2024_ageing_cesd10", d, c10, [0, 1, 2, 3], own)
    write("gao_2024_ageing_gad7", d, g7, [0, 1, 2, 3], own)


if __name__ == "__main__":
    main()
