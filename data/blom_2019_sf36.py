#!/usr/bin/env python3
# Source: https://doi.org/10.1371/journal.pone.0226613
# DOI: 10.1371/journal.pone.0226613
# Blom, E. E., Aadland, E., Skrove, G. K., Solbraa, A. K., & Oldervoll, L. M. (2019). Health-related quality of life and intensity-specific physical activity in high-risk adults attending a behavior change service within primary care. PLOS ONE, 14(12), e0226613. https://doi.org/10.1371/journal.pone.0226613
# Data: journal.pone.0226613.s004.sav
# License: CC BY 4.0 (stated in the article)
# Codebook: none
# 997 people at the start of a lifestyle program; 923 answered at least one item.
# 35 of the 36 items are used, as answered. The question on walking a hundred metres is missing: the column in its place, sf11_SP1, is a copy of C3_8_SP1 (walking several hundred metres).
# Item text: shipped in English (RAND 36-Item Health Survey 1.0, free to use with credit). The SPSS labels hold part of the Norwegian wording, a translation with no grant found.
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
CACHE = os.path.join(ROOT, "automated_finding", "runs", "raw_cache", "blom_2019_sf36")
FILES = {
    'journal.pone.0226613.s004.sav': ('https://journals.plos.org/plosone/article/file?type=supplementary&id=10.1371/journal.pone.0226613.s004',
        '642de895d05ea1de08ed427b4c4d943d76668c87927bab1b7c5ccbce1ae1159e'),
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
    d = pd.read_spss(raw('journal.pone.0226613.s004.sav'), convert_categoricals=False)
    assert len(d) == 997
    d["id"] = range(1, 998)
    d["cov_age"] = d["Alder"]
    d["cov_sex"] = d["A1_SP1"].map({1: "female", 2: "male"})
    d["cov_education"] = d["A7_SP1"].map({1: "primary school", 2: "upper secondary school", 3: "higher education, up to 3 years", 4: "higher education, more than 3 years"})
    items = ["C1_SP1", "C2_SP1"] + [f"C3_{i}_SP1" for i in range(1, 10)] + [f"C4_{i}_SP1" for i in range(1, 5)]
    items += [f"C5_{i}_SP1" for i in range(1, 4)] + ["C6_SP1", "C7_SP1", "C8_SP1"] + [f"C9_{i}_SP1" for i in range(1, 10)]
    items += ["C10_SP1"] + [f"C11_{i}_SP1" for i in range(1, 5)]
    assert len(items) == 35
    write("blom_2019_sf36", d, items, list(range(1, 7)), ["cov_age", "cov_sex", "cov_education"])


if __name__ == "__main__":
    main()
