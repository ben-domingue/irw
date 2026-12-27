#!/usr/bin/env python3
# Source: https://doi.org/10.1371/journal.pone.0228197
# DOI: 10.1371/journal.pone.0228197
# Cameron, C., Lee, H. Y., Anderson, C. B., Trachtenberg, J., & Chang, S. (2020). The role of scientific communication in predicting science identity and research career intention. PLOS ONE, 15(2), e0228197. https://doi.org/10.1371/journal.pone.0228197
# Data: journal.pone.0228197.s001.xls
# License: CC BY 4.0 (stated in the article)
# Codebook: none
# 186 rows, one per trainee; about 155 answered. The other scales are in the file as means only.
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
CACHE = os.path.join(ROOT, "automated_finding", "runs", "raw_cache", "cameron_2020_sciencecomm")
FILES = {
    'journal.pone.0228197.s001.xls': ('https://journals.plos.org/plosone/article/file?type=supplementary&id=10.1371/journal.pone.0228197.s001',
        'ba4d6bdcfbd1076d27ecf5d0ab1de203410eb39909cd7801ed190e0178eb5dd0'),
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
    d = pd.read_excel(raw('journal.pone.0228197.s001.xls'))
    assert len(d) == 186
    d["id"] = range(1, 187)
    d["cov_postdoc_code"] = d["Acadmic_rank"]
    d["cov_sex_code"] = d["Sex"]
    covs = ['cov_postdoc_code', 'cov_sex_code']
    write("cameron_2020_sciencecomm_outcomes", d, [f"Outcome_expectation{i}" for i in range(1, 6)], list(range(1, 6)), covs)
    write("cameron_2020_sciencecomm_identity", d, [f"Identity{i}" for i in range(1, 5)], list(range(1, 6)), covs)


if __name__ == "__main__":
    main()
