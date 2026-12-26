#!/usr/bin/env python3
# Source: https://zenodo.org/records/21132246
# DOI: 10.5281/zenodo.21132246
# Abusalim, N., & Batool, A. (2026). Dataset for: From Thought to Prompt: Perceived Cognitive Organization and Linguistic Change in AI-Mediated Writing [Data set]. Zenodo. https://doi.org/10.5281/zenodo.21132246
# Data: The_Impact_of_AI_on_Human_Thinking_and_Language_Responses_2_.xlsx
# License: CC BY 4.0 (stated on the deposit)
# Codebook: none
# 119 university students and graduates. 14 statements on writing with generative AI, 1 strongly disagree to 5 strongly agree, shown in English and Arabic.
# Q11 is marked "(reverse" in its header; it is as answered. The submission time is left out.
# cov_repeated_row marks later rows that repeat an earlier row's answers to all items of the tables below.
# Item text: not shipped -- full English and Arabic wording is in the column headers and appears to be the authors' own; whether it is has not been checked.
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
CACHE = os.path.join(ROOT, "automated_finding", "runs", "raw_cache", "abusalim_2026_ai_writing")
FILES = {
    'The_Impact_of_AI_on_Human_Thinking_and_Language_Responses_2_.xlsx': ('https://zenodo.org/api/records/21132246/files/The%20Impact%20of%20AI%20on%20Human%20Thinking%20and%20Language%20%28Responses%29%20%282%29.xlsx/content',
        '87798e8f5bb8eb23b78a2bd8d8525173bdc54a6bfc95c14b3e7a4dac15f5e151'),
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
    d = pd.read_excel(raw('The_Impact_of_AI_on_Human_Thinking_and_Language_Responses_2_.xlsx'))
    assert d.shape == (119, 17)
    d["id"] = range(1, 120)
    d["cov_gender"] = d.iloc[:, 1].str.extract("(Female|Male)", expand=False).str.lower()
    items = {c: c.split(".")[0].strip() for c in d.columns[3:17]}
    assert list(items.values()) == [f"Q{i}" for i in range(1, 15)]
    for c in items:
        d[c] = pd.to_numeric(d[c].str.strip().str[0])
    ALL = list(items)
    d["cov_repeated_row"] = (d[ALL].duplicated() & (d[ALL].nunique(axis=1) >= 3)).astype(int)
    write("abusalim_2026_ai_writing", d, items, [1, 2, 3, 4, 5], ["cov_gender", "cov_repeated_row"])


if __name__ == "__main__":
    main()
