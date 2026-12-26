#!/usr/bin/env python3
# Source: https://osf.io/9d8tv/
# DOI: 
# Nogalski, S., & Rogoza, R. (2025). Chronotype and daily social connectedness [Data set]. OSF. https://osf.io/9d8tv/
# Data: DataBase-Baseline.sav, DataBase-Journal.sav
# License: CC0 1.0 (stated on the deposit)
# Codebook: none
# Polish adults, 224 people. No DOI on the deposit.
# messi: Morningness-Eveningness-Stability Scale improved, 15 items, 1-5, as answered (the _R copies are not used).
# social_connectedness: 3 statements about the day before, slider 0-100, once a day for 30 days; wave is the diary day. Dates and times are left out.
# Item text: not shipped -- Polish wording is in the variable labels, but both are published scales with no terms found.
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
CACHE = os.path.join(ROOT, "automated_finding", "runs", "raw_cache", "nogalski_2025_chronotype")
FILES = {
    'DataBase-Baseline.sav': ('https://osf.io/download/823zt/',
        '1689222cc5098229e8cbb36837545354e4c2760a8647b632b5329a8d8941b313'),
    'DataBase-Journal.sav': ('https://osf.io/download/vwa64/',
        '90bb76f53b145dec7cc5826fefa4948c200b651cc4d1b71d5c06e1a61101c557'),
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
    d = pd.read_spss(raw("DataBase-Baseline.sav"), convert_categoricals=False)
    assert len(d) == 224 and d["ID_NEW"].is_unique
    d["id"] = d["ID_NEW"].astype(int)
    d["cov_gender"] = d["M0"].map({0: "female", 1: "male", 2: "non-binary"})
    items = [f"Messi_{i}" for i in range(1, 6)] + [f"Messi_6_{i}" for i in range(1, 11)]
    write("nogalski_2025_messi", d, items, [1, 2, 3, 4, 5], ["cov_gender"])
    j = pd.read_spss(raw("DataBase-Journal.sav"), convert_categoricals=False)
    j["id"] = j["ID_NEW"].astype(int)
    assert set(j["id"]) == set(d["id"])
    j["wave"] = j["dzien"].astype(int)
    j = j.merge(d[["id", "cov_gender"]], on="id")
    write("nogalski_2025_social_connectedness", j, ["SC_1", "SC_2", "SC_3"], list(range(101)), ["wave", "cov_gender"])


if __name__ == "__main__":
    main()
