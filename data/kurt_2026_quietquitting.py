#!/usr/bin/env python3
# Source: https://zenodo.org/records/22552833
# DOI: 10.5281/zenodo.22552833
# Kurt, N., Bahcecioglu Turan, G., & Demir, M. (2026). Adaptation of the Quiet Quitting Scale into Turkish: A methodological study. PLOS ONE, 21(10), e0357582. https://doi.org/10.1371/journal.pone.0357582
# Data: Data.xlsx
# License: CC BY 4.0 (stated on the deposit)
# Codebook: none
# The Turkish headings are damaged, so items are named q1 to q9 by the number in the heading. Nobody gave item 8 an answer above 3.
# Item text: not shipped -- a published scale; the headings are damaged and cut short.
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
CACHE = os.path.join(ROOT, "automated_finding", "runs", "raw_cache", "kurt_2026_quietquitting")
FILES = {
    'Data.xlsx': ('https://zenodo.org/api/records/22552833/files/Data.xlsx/content',
        'd2c7afb960848ef2c65ab457b8ad0d5916d865ae5373dbcab663a72a46bec8eb'),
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
    d = pd.read_excel(raw('Data.xlsx'))
    k = len(d.columns) - 9
    assert [c[1:3] for c in d.columns[k:]] == [f"{i}." for i in range(1, 10)]
    d = d.rename(columns={c: f"q{i}" for i, c in enumerate(d.columns[k:], 1)})
    assert len(d) == 150
    d["id"] = range(1, 151)
    d["cov_gender_code"] = d.iloc[:, 0]
    d["cov_age_band"] = d.iloc[:, 1]
    d["cov_education"] = d.iloc[:, 3]
    covs = ['cov_gender_code', 'cov_age_band', 'cov_education']
    write("kurt_2026_quietquitting", d, [f"q{i}" for i in range(1, 10)], list(range(1, 6)), covs)


if __name__ == "__main__":
    main()
