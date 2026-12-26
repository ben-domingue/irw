#!/usr/bin/env python3
# Source: https://journals.plos.org/plosone/article?id=10.1371/journal.pone.0333470
# DOI: 10.1371/journal.pone.0333470
# Zhao, L., Jiang, H., Attan, S. A., Ibrahim, K. F. K., & Han, B. (2025). Exploring the impact of classroom climate on music aesthetic literacy in nonmusic majors. PLOS One, 20(10), e0333470. https://doi.org/10.1371/journal.pone.0333470
# Data: pone.0333470.s001.xlsx
# License: CC BY 4.0 (stated on the deposit)
# Codebook: none
# University students in China who are not music majors, 305 people. Classroom climate and music aesthetic literacy, 1-5.
# physical_environment PE1-6; teacher_student TSI1-8; music_literacy: habit A1-7, attitude B1-4, knowledge C1-4, performance and appreciation D1-10.
# Items PR1-5 and TOTL1-5 are left out: neither the article nor the file says what they are.
# The authors' related deposit (figshare 28138808, 505 people) is not used: 94 of its rows repeat the answers of another row, and 161 of these 305 rows are also in it.
# Item text: not shipped -- item codes only.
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
CACHE = os.path.join(ROOT, "automated_finding", "runs", "raw_cache", "zhao_2025_music_literacy")
FILES = {
    'pone.0333470.s001.xlsx': ('https://ndownloader.figshare.com/files/58545226',
        '08ecfc90d8577aefa58f413f7bc4c803e731446fa0b5224c36f143ffebf26c56'),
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
    d = pd.read_excel(raw("pone.0333470.s001.xlsx"))
    assert len(d) == 305
    d["id"] = range(1, 306)
    five = [1, 2, 3, 4, 5]
    write("zhao_2025_physical_environment", d, [f"PE{i}" for i in range(1, 7)], five, [])
    write("zhao_2025_teacher_student", d, [f"TSI{i}" for i in range(1, 9)], five, [])
    write("zhao_2025_music_literacy", d, [f"{p}{i}" for p, n in (("A", 7), ("B", 4), ("C", 4), ("D", 10)) for i in range(1, n + 1)], five, [])


if __name__ == "__main__":
    main()
