#!/usr/bin/env python3
# Source: https://doi.org/10.6084/m9.figshare.28404638
# DOI: 10.6084/m9.figshare.28404638
# Vasilopoulos, E., Angelopoulos, E., Masdrakis, V., Tzavellas, E., & Papageorgiou, C. (2026). Semantic Differential Ratings of Death in Patients with Panic Disorder: A Case-Control Study [Data set]. figshare. https://doi.org/10.6084/m9.figshare.28404638
# Data: 01_Patients_Dataset.xlsx, 02_Controls_Dataset.xlsx
# License: CC BY 4.0 (stated in the deposit)
# Codebook: https://ndownloader.figshare.com/files/66492518
# Greek adults, 66 patients with panic disorder and 50 controls (each workbook has 100 numbered rows; the rest are blank).
# Meaning of death on 12 word pairs of the Osgood semantic differential, 1 the first word of the pair to 7 the second (for example pleasant to unpleasant).
# Patients and controls are both numbered from 1, so controls are numbered on from 101; cov_group says which is which.
# Item text: shipped (Greek questionnaire, English version in the deposit).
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
CACHE = os.path.join(ROOT, "automated_finding", "runs", "raw_cache", "vasilopoulos_2026_death_semantic_differential")
FILES = {
    '01_Patients_Dataset.xlsx': ('https://ndownloader.figshare.com/files/66492530',
        '0659273b3e6e1dc6ddc97ae53b9c37715c7e4f31a3af8fc0b7c2c1878d131b13'),
    '02_Controls_Dataset.xlsx': ('https://ndownloader.figshare.com/files/66492527',
        '3b82fb333540f58e5d187dca4ddf5380bf17e56dffbd1c33caeb9b61977fa37c'),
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
    parts = []
    for group, name, sheet, start in (("panic disorder", "01_Patients_Dataset.xlsx", "Osgood Semantic", 0),
                                      ("control", "02_Controls_Dataset.xlsx", "Osgood Semantic Differential", 100)):
        x = pd.read_excel(raw(name), sheet_name=sheet).merge(pd.read_excel(raw(name), sheet_name="Demographics"), on="Id", validate="1:1")
        x["id"] = x["Id"] + start
        x["cov_group"] = group
        parts.append(x)
    d = pd.concat(parts, ignore_index=True)
    d["cov_age"] = d["Age"]
    d["cov_gender"] = d["Sex"].map({1: "male", 2: "female"})
    write("vasilopoulos_2026_death_semantic_differential", d, [f"Q{i}" for i in range(1, 13)], [1, 2, 3, 4, 5, 6, 7],
          ["cov_group", "cov_age", "cov_gender"])


if __name__ == "__main__":
    main()
