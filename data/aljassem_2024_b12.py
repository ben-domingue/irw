#!/usr/bin/env python3
# Source: https://doi.org/10.1371/journal.pone.0297976
# DOI: 10.1371/journal.pone.0297976
# Al Jassem, O., Kheir, K., Ismail, A., Abou-Abbas, L., Masri, A., Haddad, C., Masry, J. E., & Nasrallah, K. (2024). Vitamin B12 deficiency and neuropsychiatric symptoms in Lebanon: A cross-sectional study of vegans, vegetarians, and omnivores. PLOS ONE, 19(4), e0297976. https://doi.org/10.1371/journal.pone.0297976
# Data: journal.pone.0297976.s001.xlsx
# License: CC BY 4.0 (stated in the article)
# Codebook: none
# 483 adults. The answers are words in the file and are numbered here in their order; the column headings do not hold the questions, so items are numbered in the order of the columns.
# Item text: not shipped -- no item wording in the file (PHQ-9, Insomnia Severity Index, GAD-7).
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
CACHE = os.path.join(ROOT, "automated_finding", "runs", "raw_cache", "aljassem_2024_b12")
FILES = {
    'journal.pone.0297976.s001.xlsx': ('https://journals.plos.org/plosone/article/file?type=supplementary&id=10.1371/journal.pone.0297976.s001',
        '2bd026c3661cbbc256290514cc4b3af89afaff2a3cabb53593b33412f224095e'),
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
    d = pd.read_excel(raw('journal.pone.0297976.s001.xlsx'))
    assert len(d) == 483
    d.columns = [str(c) for c in d.columns]
    d["id"] = range(1, 484)
    d["cov_sex"] = d["Gender"].astype("string").str.strip()
    d["cov_age"] = pd.to_numeric(d["Age"], errors="coerce")
    diet = [c for c in d.columns if c.startswith("You would best describe")][0]
    d["cov_diet"] = d[diet].astype("string").str.strip()
    i = [k for k, c in enumerate(d.columns) if c.startswith("Select the best option for each row")]
    assert len(i) == 9 and i[-1] - i[0] == 8
    s = i[0]
    few = {"never": 0, "not at all sure": 0, "several days": 1, "more than half of the days": 2, "over half the days": 2, "nearly every day": 3}
    worst = [({"none": 0, "mild": 1, "moderate": 2, "severe": 3, "very severe": 4})] * 3 + [
        {"very satisfied": 0, "satisfied": 1, "moderately satisfied": 2, "dissatisfied": 3, "very dissatisfied": 4},
        {"not at all noticeable": 0, "a little": 1, "somewhat": 2, "much": 3, "much noticeable": 3, "very much noticeable": 4},
        {"not at all worried": 0, "a little": 1, "somewhat": 2, "much": 3, "very much worried": 4},
        {"not at all interfering": 0, "a little": 1, "somewhat": 2, "much": 3, "very much interfering": 4}]
    cols = list(d.columns)
    for name, a, maps, allowed in (("phq9", s, [few] * 9, [0, 1, 2, 3]), ("isi", s + 9, worst, [0, 1, 2, 3, 4]), ("gad7", s + 16, [few] * 7, [0, 1, 2, 3])):
        x = d[["id", "cov_sex", "cov_age", "cov_diet"]].copy()
        for j, m in enumerate(maps):
            v = d[cols[a + j]].astype("string").str.strip().str.lower()
            x[f"{name}_{j + 1}"] = v.map(m)
            assert x[f"{name}_{j + 1}"].notna().sum() == v.notna().sum(), (cols[a + j], set(v.dropna()) - set(m))
        write("aljassem_2024_b12_" + name, x, [f"{name}_{j + 1}" for j in range(len(maps))], allowed, ["cov_sex", "cov_age", "cov_diet"])


if __name__ == "__main__":
    main()
