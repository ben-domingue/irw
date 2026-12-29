#!/usr/bin/env python3
# Source: https://doi.org/10.1371/journal.pone.0354487
# DOI: 10.1371/journal.pone.0354487
# Carvache-Franco, M., Hernández-Lara, A. B., Carvache-Franco, O., & Carvache-Franco, W. (2026). Motivations and segmentation of instagram users as a social network site: Their sociodemographic profiles, satisfaction and loyalty. PLOS One, 21(7), e0354487. https://doi.org/10.1371/journal.pone.0354487
# Data: journal.pone.0354487.s003.xlsx
# License: CC BY 4.0 (stated in the article)
# Codebook: https://journals.plos.org/plosone/article/file?type=supplementary&id=10.1371/journal.pone.0354487.s001
# 355 users after the row with the questions. The two single questions on satisfaction and loyalty are not used.
# Item text: not shipped -- the first row of the file has the English wording; the motives are adapted from published lists.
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
CACHE = os.path.join(ROOT, "automated_finding", "runs", "raw_cache", "carvachefranco_2026_instagram")
FILES = {
    'journal.pone.0354487.s003.xlsx': ('https://journals.plos.org/plosone/article/file?type=supplementary&id=10.1371/journal.pone.0354487.s003',
        '8b0f81042421e4854d1f75b9e97fb9314cc47b25524f8243f0ce586c79835352'),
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
    d = pd.read_excel(raw('journal.pone.0354487.s003.xlsx')).iloc[1:].reset_index(drop=True)
    assert len(d) == 355
    d["id"] = range(1, 356)
    d["cov_gender"] = d["gender"]
    d["cov_age"] = d["age"]
    d["cov_marital"] = d["marital_status"]
    scales = {
        'motives': [f"V3.{i}" for i in range(1, 24)],
    }
    every = [c for v in scales.values() for c in v]
    covs = ['cov_gender', 'cov_age', 'cov_marital']
    for name, items in scales.items():
        write("carvachefranco_2026_instagram_" + name, d, items, list(range(1, 6)), covs)


if __name__ == "__main__":
    main()
