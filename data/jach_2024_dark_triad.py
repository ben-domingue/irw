#!/usr/bin/env python3
# Source: https://zenodo.org/records/10983775
# DOI: 10.5281/zenodo.10983775
# Jach, Ł. (2024). Moral dilemmas: Insights about morality from forced choice and budget allocation methods [Data set]. Zenodo. https://doi.org/10.5281/zenodo.10983775
# Data: OSF_MORAL_DILLEMAS_17042024.xlsx
# License: CC BY 4.0 (stated on the deposit)
# Codebook: none
# 268 adults. Short Dark Triad, 27 items, 1-5, as answered (the file's REV_ copies are not used).
# The reversed copies are of SDT_5, 9, 17, 21 and 23, not the positions in the published scale, so the item order here is not the published one.
# The ten forced choices between moral foundations are left out: the options have no order.
# Item text: not shipped -- item numbers only, and their order differs from the published SD3.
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
CACHE = os.path.join(ROOT, "automated_finding", "runs", "raw_cache", "jach_2024_dark_triad")
FILES = {
    'OSF_MORAL_DILLEMAS_17042024.xlsx': ('https://zenodo.org/api/records/10983775/files/OSF_MORAL_DILLEMAS_17042024.xlsx/content',
        'f2099f96936ffc584edf98802833936864786b56d0702d857952c28e17253924'),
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
    d = pd.read_excel(raw("OSF_MORAL_DILLEMAS_17042024.xlsx"))
    assert len(d) == 268 and d["PARTICIPANT"].is_unique
    d["id"] = d["PARTICIPANT"]
    d["cov_gender"] = d["Sex"].str.lower()
    d["cov_age"] = d["Age"]
    write("jach_2024_dark_triad", d, [f"SDT_{i}" for i in range(1, 28)], [1, 2, 3, 4, 5], ["cov_gender", "cov_age"])


if __name__ == "__main__":
    main()
