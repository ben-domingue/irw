#!/usr/bin/env python3
# Source: https://doi.org/10.34820/FK2/DA8ELS
# DOI: 10.34820/FK2/DA8ELS
# Ariyanti, M., Tantra, T., & Robiyani, C. A. (2022). PENGARUH KUALITAS LAYANAN DALAM KEPUASAN PELANGGAN DAN LOYALITAS PELANGGAN PADA LINKAJA SYARIAH DI JAWA BARAT [Data set]. Telkom University Dataverse. https://doi.org/10.34820/FK2/DA8ELS
# Data: data_link_aja_syariah_dataverse.xlsx
# License: CC0 1.0 (stated on the deposit)
# Codebook: none
# Users of the LinkAja Syariah payment app in West Java, Indonesia, 361 people, resp 1-4 as in the file. 14 statements on service quality, 6 on satisfaction, 9 on loyalty, in the order of the deposit's title; the file has no codes, so items are the block prefix and the position.
# Item text: not shipped -- the first row holds the Indonesian statements, whose service and loyalty blocks follow the published E-S-QUAL, E-RecS-QUAL and loyalty scales; terms not established.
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
CACHE = os.path.join(ROOT, "automated_finding", "runs", "raw_cache", "ariyanti_2022_linkaja")
FILES = {
    'data_link_aja_syariah_dataverse.xlsx': ('https://dataverse.telkomuniversity.ac.id/api/access/datafile/4370',
        '95770fe6867e037be4b03daba8d66d65e6d527a558f9fdcfbec6c2f738d37c43'),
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
    d = pd.read_excel(raw('data_link_aja_syariah_dataverse.xlsx'), header=None)
    head = [" ".join(str(v).split()) for v in d.iloc[1 if pd.isna(d.iloc[0, 0]) else 0]]
    assert head[0].startswith("Saya dapat mengakses") and head[14].startswith("Saya puas dengan keputusan") and head[20].startswith("Saya akan melakukan penggunaan ulang")
    d = d[pd.to_numeric(d[0], errors="coerce").notna()].copy()
    assert d.shape == (361, 29)
    d["id"] = range(1, 362)
    for table, a, b, p in [("ariyanti_2022_service_quality", 0, 13, "sq"), ("ariyanti_2022_satisfaction", 14, 19, "sat"), ("ariyanti_2022_loyalty", 20, 28, "loy")]:
        write(table, d, {c: f"{p}{c - a + 1}" for c in range(a, b + 1)}, [1, 2, 3, 4], [])


if __name__ == "__main__":
    main()
