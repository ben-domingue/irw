#!/usr/bin/env python3
# Source: https://zenodo.org/records/24662449
# DOI: 10.5281/zenodo.24662449
# Fatur, L., Petrovcic, A., Zager Kocjan, G., & Bartol, J. (2026). Survey on online privacy management and personality [Data set]. Zenodo.
# Data: Dataset_Privacy_Personality_SLO26.csv
# License: CC BY-NC 4.0 (Zenodo record)
# Codebook: Codebook_English.xlsx in the deposit
# Slovenian internet users, 732 records; the 29 answered by someone other than the invited person are left out.
#   privacy_protection   PPB1-4, protective behaviour, 1 never to 5 always (6 and 7, "don't know", are missing)
#   privacy_intention    PPM1-4, 1-7
#   privacy_efficacy     PSE1-4, 1-7
#   privacy_concern      PC1-4, 1-7
#   privacy_cynicism_short  PCYN1-4, 1-7
#   privacy_cynicism     MIS1-7 mistrust, UNC1-6 uncertainty, PWR1-5 powerlessness, RES1-5 resignation, 1-7
#   mini_ipip            E, A, C, N, O 1-4, Mini-IPIP, 1 very inaccurate to 5 very accurate, as answered (not reversed)
# Negative codes are missing answers. cov_birth_year is the year given, not a date.
# Item text: not shipped -- wording is in the codebooks; adapted from published scales whose rights were not checked.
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
CACHE = os.path.join(ROOT, "automated_finding", "runs", "raw_cache", "fatur_2026_online_privacy")
FILES = {
    "Dataset_Privacy_Personality_SLO26.csv": ("https://zenodo.org/api/records/24662449/files/Dataset_Privacy_Personality_SLO26.csv/content",
        "a6421fe5209c76aad86a99e53582831bda9ba142ae92747051940cca20db1e7b"),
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
    d = pd.read_csv(raw("Dataset_Privacy_Personality_SLO26.csv"))
    assert len(d) == 732, d.shape
    d = d[d["RESP"] == 1].reset_index(drop=True)
    d["id"] = range(1, len(d) + 1)
    d["cov_birth_year"] = d["AGE"].where(d["AGE"] > 1900).astype("Int64")
    d["cov_gender"] = d["GNDR"].map({1: "woman", 2: "man", 3: "other"})
    covs = ["cov_birth_year", "cov_gender"]
    cyn = [f"{p}{i}" for p, k in (("MIS", 7), ("UNC", 6), ("PWR", 5), ("RES", 5)) for i in range(1, k + 1)]
    r5, r7 = [1, 2, 3, 4, 5], [1, 2, 3, 4, 5, 6, 7]
    blocks = [("privacy_protection", [f"PPB{i}" for i in range(1, 5)], r5), ("privacy_intention", [f"PPM{i}" for i in range(1, 5)], r7),
              ("privacy_efficacy", [f"PSE{i}" for i in range(1, 5)], r7), ("privacy_concern", [f"PC{i}" for i in range(1, 5)], r7),
              ("privacy_cynicism_short", [f"PCYN{i}" for i in range(1, 5)], r7), ("privacy_cynicism", cyn, r7),
              ("mini_ipip", [f"{t}{i}" for t in "EACNO" for i in range(1, 5)], r5)]
    pos = d[[c for _, cols, _ in blocks for c in cols]]
    assert not repeated(pos.where(pos > 0), list(pos.columns)).any()
    for table, cols, allowed in blocks:
        write("fatur_2026_" + table, d, cols, allowed, covs)


if __name__ == "__main__":
    main()
