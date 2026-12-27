#!/usr/bin/env python3
# Source: https://zenodo.org/records/10920521
# DOI: 10.5281/zenodo.10920521
# Abdul Razak, S. F., Yogarayan, S., Ali Bukar, U., & Sayeed, M. S. (2025). Managing flash flood crises with cultural perspectives: A user-centric feature identification study. PLOS ONE, 20(2), e0318996. https://doi.org/10.1371/journal.pone.0318996
# Data: GGC-flood.xlsx
# License: CC BY 4.0 (stated on the deposit)
# Codebook: none
# Items are named by block and position in the block, because the headings are whole sentences. Beliefs are 1 agree and 0 disagree. "Others" with a free answer is not used, nor are the free-text columns.
# Item text: shipped (the column headings are the full English wording).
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
CACHE = os.path.join(ROOT, "automated_finding", "runs", "raw_cache", "abdulrazak_2025_flood")
FILES = {
    'GGC-flood.xlsx': ('https://zenodo.org/api/records/10920521/files/GGC-flood.xlsx/content',
        '8fd24b2e977b18dc3435a075956e5c05eb361fc26af9b406103b3ca48895e5c4'),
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
    d = pd.read_excel(raw('GGC-flood.xlsx'))
    blocks = {"source": [6, 8] + list(range(10, 21)), "belief": list(range(24, 30)), "drive": list(range(30, 40)), "avoid": list(range(41, 50))}
    d = d.rename(columns={d.columns[k]: f"{b}_{i}" for b, ks in blocks.items() for i, k in enumerate(ks, 1)})
    for i in range(1, 7):
        d[f"belief_{i}"] = d[f"belief_{i}"].map({"Agree": 1, "Disagree": 0})
    assert len(d) == 351
    d["id"] = range(1, 352)
    d["cov_gender"] = d["Gender"].str.lower()
    d["cov_age"] = pd.to_numeric(d["Age"], errors="coerce")
    covs = ['cov_gender', 'cov_age']
    write("abdulrazak_2025_flood_sources", d, [f"source_{i}" for i in range(1, 14)], list(range(1, 6)), covs)
    write("abdulrazak_2025_flood_drive", d, [f"drive_{i}" for i in range(1, 11)], list(range(0, 6)), covs)
    write("abdulrazak_2025_flood_avoid", d, [f"avoid_{i}" for i in range(1, 10)], list(range(0, 6)), covs)
    write("abdulrazak_2025_flood_beliefs", d, [f"belief_{i}" for i in range(1, 7)], list(range(0, 2)), covs)


if __name__ == "__main__":
    main()
