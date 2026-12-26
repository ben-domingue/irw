#!/usr/bin/env python3
# Source: https://zenodo.org/records/23728603
# DOI: 10.5281/zenodo.23728603
# Söylemez-Karakoç, B., Irmak, S., & Aytaç, S. E. (2026). Replication materials for: Populist attitudes and support for undemocratic practices [Data set]. Zenodo. https://doi.org/10.5281/zenodo.23728603
# Data: SoylemezKarakocetal_IJPOR_Replication_Data.dta
# License: CC BY 4.0 (stated on the deposit)
# Codebook: https://zenodo.org/api/records/23728603/files/SoylemezKarakocetal_IJPOR_Replication_Code.do/content
# Adults in Türkiye, 2,096 people, face-to-face survey, 2024.
# populist: 4 items, 1 strongly disagree to 5 strongly agree. undemocratic: support for 6 practices that favour the person's own party, 1 would not support at all to 5 fully support.
# thermometer: feelings toward the supporters of five parties, 0-100.
# 99 (no opinion or no answer) is missing. Party choice, region and birth year are left out; cov_age is 2024 minus birth year.
# Item text: not shipped -- the Turkish wording is in the variable labels, but most labels are cut off at 80 characters.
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
CACHE = os.path.join(ROOT, "automated_finding", "runs", "raw_cache", "soylemezkarakoc_2026_populism")
FILES = {
    'SoylemezKarakocetal_IJPOR_Replication_Data.dta': ('https://zenodo.org/api/records/23728603/files/SoylemezKarakocetal_IJPOR_Replication_Data.dta/content',
        '4211c5ce22eb1f231e199382d8fe16adf12d86ec84b84df7545976d6612a222c'),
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
    d = pd.read_stata(raw('SoylemezKarakocetal_IJPOR_Replication_Data.dta'), convert_categoricals=False)
    assert len(d) == 2096
    d["id"] = range(1, 2097)
    d["cov_gender"] = d["S102"].map({1: "male", 2: "female"})
    d["cov_age"] = (2024 - d["S103"]).where(d["S103"] < 2010)
    d["cov_education"] = d["S104"].where(d["S104"] < 99)
    covs = ["cov_gender", "cov_age", "cov_education"]
    write("soylemezkarakoc_2026_populist", d, ["QID110", "QID112", "QID113", "QID114"], [1, 2, 3, 4, 5], covs)
    write("soylemezkarakoc_2026_undemocratic", d, [f"QID{i}" for i in range(156, 162)], [1, 2, 3, 4, 5], covs)
    write("soylemezkarakoc_2026_party_thermometer", d, [f"S30_S34_{i}" for i in range(1, 6)], list(range(101)), covs)


if __name__ == "__main__":
    main()
