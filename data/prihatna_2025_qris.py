#!/usr/bin/env python3
# Source: https://zenodo.org/records/17218238
# DOI: 10.5281/zenodo.17218238
# Prihatna, K. A. (2025). Behavioral Intention to Use QRIS: A Diffusion of Innovation Perspective RESPONSE DATA [Data set]. Zenodo. https://doi.org/10.5281/zenodo.17218238
# Data: Behavioral_Intention_to_Use_QRIS_A_Diffusion_of_Innovation_Perspective_RESPONSE_DATA.xlsx
# License: CC BY 4.0 (stated on the deposit)
# Codebook: none
# Answers are text, 1. SANGAT TIDAK setuju (strongly disagree) to 5. SANGAT setuju (strongly agree); the leading number is used.
# The file has the wording as column headings; the item codes are ours: a prefix for the construct and the position in the block of the questionnaire.
# Item text: not shipped -- the wording in the column headings is adapted from published diffusion of innovation scales, with no grant found.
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
CACHE = os.path.join(ROOT, "automated_finding", "runs", "raw_cache", "prihatna_2025_qris")
FILES = {
    'Behavioral_Intention_to_Use_QRIS_A_Diffusion_of_Innovation_Perspective_RESPONSE_DATA.xlsx': ('https://zenodo.org/api/records/17218238/files/Behavioral%20Intention%20to%20Use%20QRIS_A%20Diffusion%20of%20Innovation%20Perspective_RESPONSE%20DATA.xlsx/content',
        '4dd1648ac2792d6381deb4c34c26f308e15f1d255a9c8a0ab8ecf15e10d0eec5'),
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
    d = pd.read_excel(raw('Behavioral_Intention_to_Use_QRIS_A_Diffusion_of_Innovation_Perspective_RESPONSE_DATA.xlsx'))
    new = {start + i: f"{p}{i + 1}" for p, start, n in [('CP', 5, 5), ('CX', 10, 5), ('OB', 15, 5), ('RA', 20, 5), ('TR', 25, 5), ('BI', 30, 5)] for i in range(n)}
    d.columns = [new.get(i, str(c).strip()) for i, c in enumerate(d.columns)]
    for c in [f"{p}{i}" for p in ("CP", "CX", "OB", "RA", "TR", "BI") for i in range(1, 6)]:
        d[c] = d[c].str.strip().str[0].astype(int)
    assert len(d) == 262
    d["id"] = range(1, 263)
    d["cov_gender"] = d["Jenis Kelamin Anda"].map({'Pria': 'male', 'Wanita': 'female', 'Laki-laki': 'male', 'Laki-Laki': 'male', 'Perempuan': 'female'})
    d["cov_age"] = d["Umur Anda saat ini"].str.extract(r"(\d+)", expand=False).astype(int)
    d["cov_daily_use"] = (d["Penggunaan QRIS"].str.strip() == "Setiap hari").astype(int)
    covs = ['cov_gender', 'cov_age', 'cov_daily_use']
    write("prihatna_2025_qris_compatibility", d, [f"CP{i}" for i in range(1, 6)], list(range(1, 6)), covs)
    write("prihatna_2025_qris_complexity", d, [f"CX{i}" for i in range(1, 6)], list(range(1, 6)), covs)
    write("prihatna_2025_qris_observability", d, [f"OB{i}" for i in range(1, 6)], list(range(1, 6)), covs)
    write("prihatna_2025_qris_advantage", d, [f"RA{i}" for i in range(1, 6)], list(range(1, 6)), covs)
    write("prihatna_2025_qris_trialability", d, [f"TR{i}" for i in range(1, 6)], list(range(1, 6)), covs)
    write("prihatna_2025_qris_intention", d, [f"BI{i}" for i in range(1, 6)], list(range(1, 6)), covs)


if __name__ == "__main__":
    main()
