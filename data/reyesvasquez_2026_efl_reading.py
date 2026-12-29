#!/usr/bin/env python3
# Source: https://doi.org/10.6084/m9.figshare.35306950.v1
# DOI: 10.6084/m9.figshare.35306950.v1
# Paper: Reyes-Vásquez (2026), English as a Foreign Language Reading Comprehension Measure (EFL-RCM), figshare.
# Data: EFL-RCM_deidentified.csv
# License: CC BY 4.0 (DataCite record of the figshare DOI)
# Codebook: none
# English reading comprehension test, 35 items scored 0/1, 264 upper-secondary students in
# Honduras. Missing answers are omissions and stay missing. All 35 items are kept; the author
# later dropped IT1, IT2, IT11, IT26 and IT32.
# Item text: not shipped -- the deposit has item numbers only.
# PII: no names, contact details, dates or locations in the file.
# id is the row position in the source file; resp is as recorded unless stated above.

import hashlib
import os
import sys
import urllib.request

import pandas as pd

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from irw_validate._checks import run_qc  # noqa: E402

OUT = os.path.join(ROOT, "automated_finding", "irw_output")
CACHE = os.path.join(ROOT, "automated_finding", "runs", "raw_cache", "reyesvasquez_2026_efl_reading")
FILES = {
    "EFL-RCM_deidentified.csv": ("https://ndownloader.figshare.com/files/72530686",
        "a65272dfc5320dda578ee7e8c5f4d68703e84c05bfa3f10b7a564c15ced4e451"),
}


def raw(name):
    """Download once, check the sha256, return the local path."""
    url, sha = FILES[name]
    os.makedirs(CACHE, exist_ok=True)
    path = os.path.join(CACHE, name)
    if not os.path.exists(path):
        req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 (research data)"})
        with urllib.request.urlopen(req, timeout=300) as r, open(path, "wb") as fh:
            fh.write(r.read())
    with open(path, "rb") as fh:
        assert hashlib.sha256(fh.read()).hexdigest() == sha, name + " changed at the source"
    return path


def write(table, wide, items, allowed, covs):
    """Melt `items` ({source column: item code}) and write one IRW table."""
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
    long = long[["id", "item", "resp"] + covs].sort_values(["id", "item"])
    assert not long.duplicated(["id", "item"] + (["wave"] if "wave" in covs else [])).any()
    assert long["id"].nunique() >= 100 and long["item"].nunique() == len(items)
    fails = [c for c in run_qc(long, permitted_values=allowed) if c.status == "fail"]
    assert not fails, fails
    os.makedirs(OUT, exist_ok=True)
    long.to_csv(os.path.join(OUT, table + ".csv"), index=False)
    print(f"{table}: {long['id'].nunique()} ids, {long['item'].nunique()} items, {len(long)} rows")


def main():
    d = pd.read_csv(raw("EFL-RCM_deidentified.csv"))
    assert d.shape == (264, 35), d.shape
    d["id"] = range(1, len(d) + 1)
    items = {f"IT{i}": f"IT{i}" for i in range(1, 36)}
    write("reyesvasquez_2026_efl_reading", d, items, [0, 1], [])


if __name__ == "__main__":
    main()
