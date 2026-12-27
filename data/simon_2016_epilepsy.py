#!/usr/bin/env python3
# Source: https://doi.org/10.1371/journal.pone.0150014
# DOI: 10.1371/journal.pone.0150014
# Simon, U. K., Gesslbauer, L., & Fink, A. (2016). A Three-Lesson Teaching Unit Significantly Increases High School Students’ Knowledge about Epilepsy and Positively Influences Their Attitude towards This Disease. PLOS ONE, 11(2), e0150014. https://doi.org/10.1371/journal.pone.0150014
# Data: journal.pone.0150014.s002.xlsx
# License: CC BY 4.0 (stated in the article)
# Codebook: none
# 168 pupils: 105 had the lessons (treat 1) and 63 are the control group (treat 0). wave 1 is the test before the lessons, wave 2 after them and wave 3 the follow-up. Student numbers start again in the control group, so id is the row.
# 44 yes/no questions on knowledge and attitude. The file has 2 for a correct (or wanted) answer, 1 for a wrong (or unwanted) one and 0 for "I am not sure"; here 1 is correct or wanted and 0 is any other answer. 99 is missing.
# The two opening questions (knows what epilepsy is; feels uncertain) have other codes and are left out.
# Item text: shipped (the headings hold the English wording of the authors' own questions; the pupils read them in German).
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
CACHE = os.path.join(ROOT, "automated_finding", "runs", "raw_cache", "simon_2016_epilepsy")
FILES = {
    'journal.pone.0150014.s002.xlsx': ('https://journals.plos.org/plosone/article/file?type=supplementary&id=10.1371/journal.pone.0150014.s002',
        'a3158ce15a8bdbb8fc15ba1db7dc97304d50dfbdcfb25b581245f4af2beceb03'),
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
    d = pd.read_excel(raw('journal.pone.0150014.s002.xlsx'), header=None)
    codes = d.iloc[5]
    d = d.iloc[6:].reset_index(drop=True)
    d = d[d[2].isin(["TG", "CG"])].reset_index(drop=True)
    assert d[2].value_counts().to_dict() == {"TG": 105, "CG": 63}
    d["id"] = range(1, 169)
    d["treat"] = (d[2] == "TG").astype(int)
    d["cov_age"] = d[4]
    d["cov_sex"] = d[5].map({1: "female", 2: "male"})
    items = [f"item{i}" for i in range(1, 45)]
    rows = []
    for w in (1, 2, 3):
        place = {codes[c]: c for c in codes.index if str(codes[c]).startswith(f"t{w}_item")}
        x = d[["id", "treat", "cov_age", "cov_sex"] + [place[f"t{w}_{i}"] for i in items]].copy()
        x.columns = ["id", "treat", "cov_age", "cov_sex"] + items
        x["wave"] = w
        rows.append(x)
    d = pd.concat(rows, ignore_index=True)
    for i in items:
        d[i] = pd.to_numeric(d[i], errors="coerce").map({0: 0, 1: 0, 2: 1})
    write("simon_2016_epilepsy", d, items, [0, 1], ["wave", "treat", "cov_age", "cov_sex"])


if __name__ == "__main__":
    main()
