#!/usr/bin/env python3
# Source: https://doi.org/10.1371/journal.pone.0332072
# DOI: 10.1371/journal.pone.0332072
# Kim, B., Nam, H. J., Lee, H., Park, H., & Yoon, J. Y. (2025). Intention to use a health information platform in supportive housing for people with disabilities: An application of the UTAUT model. PLOS ONE, 20(10), e0332072. https://doi.org/10.1371/journal.pone.0332072
# Data: journal.pone.0332072.s001.xlsx
# License: CC BY 4.0 (stated in the article)
# Codebook: none
# 200 people. Most give the same answer to all three or four items of a scale.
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
CACHE = os.path.join(ROOT, "automated_finding", "runs", "raw_cache", "kim_2025_healthplatform")
FILES = {
    'journal.pone.0332072.s001.xlsx': ('https://journals.plos.org/plosone/article/file?type=supplementary&id=10.1371/journal.pone.0332072.s001',
        '02e6d0276b6de5b1c7f3fde26c74a139bdbb3aabb58174f40215f534bb0dbcf7'),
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
    d = pd.read_excel(raw('journal.pone.0332072.s001.xlsx'), sheet_name='Data')
    assert len(d) == 200
    d["id"] = range(1, 201)
    d["cov_gender_code"] = d["gender"]
    covs = ['cov_gender_code']
    write("kim_2025_healthplatform_ehls", d, [f"ehls{i}" for i in range(1, 11)], list(range(1, 6)), covs)
    write("kim_2025_healthplatform_performance", d, [f"per{i}" for i in range(1, 5)], list(range(1, 6)), covs)
    write("kim_2025_healthplatform_effort", d, [f"eff{i}" for i in range(1, 5)], list(range(1, 6)), covs)
    write("kim_2025_healthplatform_social", d, [f"soc{i}" for i in range(1, 5)], list(range(1, 6)), covs)
    write("kim_2025_healthplatform_facilitating", d, [f"fac{i}" for i in range(1, 5)], list(range(1, 6)), covs)
    write("kim_2025_healthplatform_voluntary", d, [f"vol{i}" for i in range(1, 5)], list(range(1, 6)), covs)
    write("kim_2025_healthplatform_intention", d, [f"int{i}" for i in range(1, 4)], list(range(1, 6)), covs)


if __name__ == "__main__":
    main()
