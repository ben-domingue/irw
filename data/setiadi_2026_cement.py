#!/usr/bin/env python3
# Source: https://zenodo.org/records/24296472
# DOI: 10.5281/zenodo.24296472
# Setiadi, H., Alamsjah, F., Abdinagoro, S. B., & Ichsan, D. M. (2026). Survey Data and SmartPLS 4 Results for Inbound Logistics Capabilities, Procurement Excellence, and Operational Excellence in Indonesian Cement Manufacturing [Data set]. Zenodo. https://doi.org/10.5281/zenodo.24296472
# Data: Cement_Inbound_Logistics_Anonymized_Survey_Data_N159.csv
# License: CC BY 4.0 (stated on the deposit)
# Codebook: none
# 1 = strongly disagree to 5 = strongly agree. The README names the six constructs and says seven items each; DL is environmental dynamism, the only block left.
# Item text: not shipped -- the README says the wording is in an appendix of the authors' manuscript, which is not in the deposit.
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
CACHE = os.path.join(ROOT, "automated_finding", "runs", "raw_cache", "setiadi_2026_cement")
FILES = {
    'Cement_Inbound_Logistics_Anonymized_Survey_Data_N159.csv': ('https://zenodo.org/api/records/24296472/files/Cement_Inbound_Logistics_Anonymized_Survey_Data_N159.csv/content',
        '4a8812799f0ebedabf75fb0dda93552f88bc2a82b9745aec325d391944f2d1ac'),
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
    d = pd.read_csv(raw('Cement_Inbound_Logistics_Anonymized_Survey_Data_N159.csv'))
    assert len(d) == 159
    d["id"] = range(1, 160)
    covs = []
    write("setiadi_2026_cement_digital", d, [f"AD{i}" for i in range(1, 8)], list(range(1, 6)), covs)
    write("setiadi_2026_cement_inventory", d, [f"IL{i}" for i in range(1, 8)], list(range(1, 6)), covs)
    write("setiadi_2026_cement_sourcing", d, [f"SS{i}" for i in range(1, 8)], list(range(1, 6)), covs)
    write("setiadi_2026_cement_procurement", d, [f"PE{i}" for i in range(1, 8)], list(range(1, 6)), covs)
    write("setiadi_2026_cement_operations", d, [f"OE{i}" for i in range(1, 8)], list(range(1, 6)), covs)
    write("setiadi_2026_cement_dynamism", d, [f"DL{i}" for i in range(1, 8)], list(range(1, 6)), covs)


if __name__ == "__main__":
    main()
