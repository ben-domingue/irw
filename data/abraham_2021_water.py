#!/usr/bin/env python3
# Source: https://zenodo.org/records/5676551
# DOI: 10.5281/zenodo.5676551
# Abraham, J., & Salsabilla, I. (2021). Attitude Towards Water Purification Technology [Data set]. Zenodo. https://doi.org/10.5281/zenodo.5676551
# Data: Revision_2.xlsx
# License: CC BY 4.0 (stated on the deposit)
# Codebook: sheet Questionnaire of the data file
# 244 people in Indonesia; the latest revision of the file is used. The items marked as unfavourable in the questionnaire were already reversed in the data (the scale means of the file are plain means of the columns) and are returned to the answer given.
# Item text: shipped for the attitude table (sheet Questionnaire, Indonesian and English). Not shipped for the BFI and CVSCALE, which are published scales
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
CACHE = os.path.join(ROOT, "automated_finding", "runs", "raw_cache", "abraham_2021_water")
FILES = {
    'Revision_2.xlsx': ('https://zenodo.org/api/records/5676551/files/Abraham%20et%20al%20(2021)%20-%20Attitude%20towards%20water%20purification%20technology%20-%20Revision%202.xlsx/content',
        '5a15ced05bedd0a994ce92c01ec9aea206709d0c5b8cffdeebdc85c0fab2c606'),
}


def raw(name):
    """Download once, check the sha256, return the local path."""
    url, sha = FILES[name]
    os.makedirs(CACHE, exist_ok=True)
    path = os.path.join(CACHE, name)
    if not os.path.exists(path):
        req = urllib.request.Request(url, headers={"User-Agent": "irw-pipeline/1.0"})
        with urllib.request.urlopen(req, timeout=1200) as r:
            body = r.read()
        assert hashlib.sha256(body).hexdigest() == sha, name + " changed at the source"
        with open(path, "wb") as fh:
            fh.write(body)
    with open(path, "rb") as fh:
        assert hashlib.sha256(fh.read()).hexdigest() == sha, name + " changed at the source"
    return path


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
    d = pd.read_excel(raw("Revision_2.xlsx"), sheet_name="Data")
    q = pd.read_excel(raw("Revision_2.xlsx"), sheet_name="Questionnaire", header=None)
    assert len(d) == 244
    rev = [str(r[0]) for r in q.itertuples(index=False) if "nfavor" in " ".join(map(str, r))]
    assert len(rev) == 17
    for total, code, k in (("Extraversion", "E", 8),):
        assert (d[[f"{code}{i}" for i in range(1, k + 1)]].mean(axis=1) - d[total]).abs().max() < 0.01
    d["id"] = range(1, 245)
    d["cov_age"], d["cov_sex"], d["cov_used_before"] = d["Age"], d["Sex"], d["Have you ever used it?"]
    covs, five = ["cov_age", "cov_sex", "cov_used_before"], [1, 2, 3, 4, 5]
    pick = lambda codes: [f"{c}{i}" for c, k in codes for i in range(1, k + 1)]
    write("abraham_2021_water_attitude", d, pick([("DIR", 2), ("KNO", 2), ("EXT", 8), ("AFC", 2), ("CER", 3), ("IMP", 3), ("REL", 2), ("ACC", 4)]), five, covs, undo=["AFC1"], top=6)
    write("abraham_2021_water_bfi", d, pick([("E", 8), ("A", 9), ("C", 9), ("N", 8), ("O", 10)]), five, covs, undo=[x for x in rev if x != "AFC1"], top=6)
    write("abraham_2021_water_cvscale", d, pick([("PD", 5), ("UA", 5), ("COL", 6), ("MAS", 4), ("LTO", 4)]), five, covs)


if __name__ == "__main__":
    main()
