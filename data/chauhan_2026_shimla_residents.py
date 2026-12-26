#!/usr/bin/env python3
# Source: https://doi.org/10.6084/m9.figshare.31126828.v1
# DOI: 10.6084/m9.figshare.31126828.v1
# Chauhan, R. (2026). Resident Quality of Life, Ecological Values, and Tourism Attitudes in Post-Disaster Shimla [Data set]. figshare. https://doi.org/10.6084/m9.figshare.31126828.v1
# Data: datashimla.xlsx
# License: CC BY 4.0 (CC BY 4.0 on the DataCite record)
# Codebook: none
# Residents of Shimla, India, 356 people, 2024. Seven constructs, 25 items, 1-7, with the authors' codes: QOL quality of life, PEB pro-environmental behaviour, NRI nature relatedness; PCON, PATH, CST and AREJ are not spelled out in the deposit.
# Numbers in the codes skip where the authors dropped items. Ward and area are left out.
# All 25 items are in one table because four of the seven constructs are not named.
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
CACHE = os.path.join(ROOT, "automated_finding", "runs", "raw_cache", "chauhan_2026_shimla_residents")
FILES = {
    'datashimla.xlsx': ('https://ndownloader.figshare.com/files/61230004',
        'a760c363a24c46d7f499202cf74661520e1403b3ba4e6558333cf6ce50ba51b2'),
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
    d = pd.read_excel(raw("datashimla.xlsx"))
    assert len(d) == 356
    d["id"] = range(1, 357)
    d["cov_gender"] = d["GEN"].str.lower()
    d["cov_age_group"] = d["AGE"].astype(str)
    d["cov_education"] = d["EDU"]
    items = [c for c in d.columns if c.rstrip("0123456789") in ("QOL", "PEB", "PCON", "PATH", "CST", "AREJ", "NRI") and c[-1].isdigit()]
    assert len(items) == 25
    write("chauhan_2026_shimla_residents", d, items, [1, 2, 3, 4, 5, 6, 7], ["cov_gender", "cov_age_group", "cov_education"])


if __name__ == "__main__":
    main()
