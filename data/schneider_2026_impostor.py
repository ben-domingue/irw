#!/usr/bin/env python3
# Source: https://zenodo.org/records/23751539
# DOI: 10.5281/zenodo.23751539
# Schneider, Z., Atroszko, P., Cheng, Y.-C., Curtis, G., Esteves, G., Moravčíková, H., Naydenova, V., Tong, J., Jonason, P., & Charzyńska, E. (2026). Cross-Cultural Validation of the Brief Impostor Phenomenon Scale (BIPS) [Data set]. Zenodo. https://doi.org/10.5281/zenodo.23751539
# Data: Data.xlsx
# License: CC BY 4.0 (stated on the deposit)
# Codebook: https://zenodo.org/api/records/23751539/files/Codebook.csv/content
# 1,521 university students in seven countries or regions. Brief Impostor Phenomenon Scale (12, 1-7), Short Almost Perfect Scale (8, 1-7),
# Mini-IPIP neuroticism (4, 1-5). The codebook says BIPS 12 and neuroticism 2 and 4 are deposited reversed; they are turned back to the answer given
# (8 - x and 6 - x). The single self-esteem question is left out. The language of administration differs by country and is not in the file.
# Item text: Mini-IPIP shipped (English from the deposit's codebook, public domain; seven countries used their own languages). BIPS and SAPS not shipped --
# wording is in the codebook, no grant located.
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
CACHE = os.path.join(ROOT, "automated_finding", "runs", "raw_cache", "schneider_2026_impostor")
FILES = {
    'Data.xlsx': ('https://zenodo.org/api/records/23751539/files/Data.xlsx/content',
        'f10fc74a3cd8d2957400a0cea0ea1deccfbd9467f438c55ecba1004902614fff'),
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
    d = pd.read_excel(raw("Data.xlsx"))
    assert d.shape == (1521, 28) and d["ID"].is_unique
    d["id"] = d["ID"]
    d["cov_country"] = d["Country"].map({1: "Australia", 2: "Bulgaria", 3: "Czechia", 4: "Poland", 5: "China", 6: "Taiwan", 7: "Brazil"})
    d["cov_gender"] = d["Gender"].map({0: "male", 1: "female", 2: "non-binary", 3: "other"})
    for name, stem, n, top, undo in [("bips", "BIPS", 12, 7, ["BIPS_R_12_EAA"]), ("saps", "SAPS", 8, 7, []),
                                     ("miniipip_neuroticism", "MiniIPIP", 4, 5, ["MiniIPIP_neuroticism_2_R", "MiniIPIP_neuroticism_4_R"])]:
        cols = [c for c in d.columns if c.startswith(stem)]
        assert len(cols) == n, name
        write(f"schneider_2026_{name}", d, cols, list(range(1, top + 1)), ["cov_country", "cov_gender"], undo=undo, top=top + 1)


if __name__ == "__main__":
    main()
