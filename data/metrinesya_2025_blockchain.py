#!/usr/bin/env python3
# Source: https://zenodo.org/records/15073827
# DOI: 10.5281/zenodo.15073827
# Metrinesya, D. (2025). MODEL OF UTAUT 2 FOR THE ADOPTION OF BLOCKCHAIN TECHNOLOGY IN IMPROVING QUALITY OF FINANCIAL REPORTING [Data set]. Zenodo. https://doi.org/10.5281/zenodo.15073827
# Data: Hasil_Kuesioner.xlsx
# License: CC BY 4.0 (stated on the deposit)
# Codebook: none
# Answers run 1 to 6. Three rows at the end of the sheet are blank or hold factor loadings and are not used.
# Item codes and construct names follow the code prefixes of the file and the title of the study.
# Item text: not shipped -- the scales are published ones or adapted from them, with no grant found; the file has item codes only.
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
CACHE = os.path.join(ROOT, "automated_finding", "runs", "raw_cache", "metrinesya_2025_blockchain")
FILES = {
    'Hasil_Kuesioner.xlsx': ('https://zenodo.org/api/records/15073827/files/Hasil%20Kuesioner.xlsx/content',
        '5f60a9c9af0387e6235ff1ec35867121251ad93e50a23ae53ac72e440070cc33'),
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
    d = pd.read_excel(raw('Hasil_Kuesioner.xlsx'), sheet_name="ASLI BANGET")
    d = d.iloc[:132].reset_index(drop=True)
    assert len(d) == 132
    d["id"] = range(1, 133)
    covs = []
    write("metrinesya_2025_blockchain_pe", d, [f"PE{i}" for i in range(1, 13)], list(range(1, 7)), covs)
    write("metrinesya_2025_blockchain_ee", d, [f"EE{i}" for i in range(1, 13)], list(range(1, 7)), covs)
    write("metrinesya_2025_blockchain_si", d, [f"SI{i}" for i in range(1, 13)], list(range(1, 7)), covs)
    write("metrinesya_2025_blockchain_fc", d, [f"FC{i}" for i in range(1, 13)], list(range(1, 7)), covs)
    write("metrinesya_2025_blockchain_hm", d, [f"HM{i}" for i in range(1, 9)], list(range(1, 7)), covs)
    write("metrinesya_2025_blockchain_pv", d, [f"PV{i}" for i in range(1, 9)], list(range(1, 7)), covs)
    write("metrinesya_2025_blockchain_habit", d, [f"HB{i}" for i in range(1, 9)], list(range(1, 7)), covs)
    write("metrinesya_2025_blockchain_use", d, [f"UB{i}" for i in range(1, 9)], list(range(1, 7)), covs)


if __name__ == "__main__":
    main()
