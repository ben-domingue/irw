#!/usr/bin/env python3
# Source: https://doi.org/10.6084/m9.figshare.35351635
# DOI: 10.6084/m9.figshare.35351635
# Wang, N., & Chen, L. (2026). Item-level dataset and codebook for: Effects of a Four-Dimensional Interconnected BOPPPS-Based Curriculum on Multidimensional Outcomes in Undergraduate Geriatric Medicine Education [Data set]. figshare. https://doi.org/10.6084/m9.figshare.35351635
# Data: Dataset_and_codebook.xlsx
# License: CC BY 4.0 (stated in the deposit's DataCite record)
# Codebook: https://ndownloader.figshare.com/files/72695557
# After the course; treat = 1 for the intervention group. All answers are as given: the codebook lists the 38 negative items of the critical thinking scale, and reversing them raises the reliability of every part of it. 160 of the 168 people have outcomes. The five case questions scored 0 to 10 and the ratings of standardized patients are not used.
# Item text: not shipped -- the codebook names the scales only.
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
CACHE = os.path.join(ROOT, "automated_finding", "runs", "raw_cache", "wang_2026_bopps")
FILES = {
    'Dataset_and_codebook.xlsx': ('https://ndownloader.figshare.com/files/72695557',
        '48071601bfa0f3c955b042106506e3a1e561a38e91efe80fe9227bddaa3b0355'),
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
    d = pd.read_excel(raw('Dataset_and_codebook.xlsx'), sheet_name="Dataset")
    d = d[d["PI_cognition_1"].notna() | d["KN_B_1"].notna()].reset_index(drop=True)
    assert len(d) == 160
    d["id"] = range(1, 161)
    d["treat"] = (d["Group"] == "Intervention").astype(int)
    d["cov_age"] = d["Age"]
    d["cov_gender"] = d["Sex"].str.lower()
    d["cov_session"] = d["Teaching_session"]
    d["cov_baseline_knowledge"] = d["Baseline_knowledge"]
    covs = ['treat', 'cov_age', 'cov_gender', 'cov_session', 'cov_baseline_knowledge']
    write("wang_2026_bopps_identity", d, [c for c in d.columns if c.startswith("PI_") and c[-1].isdigit()], list(range(1, 7)), covs)
    write("wang_2026_bopps_critical_thinking", d, [c for c in d.columns if c.startswith("CT_") and c[-1].isdigit()], list(range(1, 7)), covs)
    write("wang_2026_bopps_autonomous_learning", d, [c for c in d.columns if c.startswith("ALS_") and c[-1].isdigit()], list(range(1, 6)), covs)
    write("wang_2026_bopps_satisfaction", d, [c for c in d.columns if c.startswith("SS_") and c[-1].isdigit()], list(range(1, 6)), covs)
    write("wang_2026_bopps_knowledge", d, [f"KN_B_{i}" for i in range(1, 51)], list(range(0, 2)), covs)


if __name__ == "__main__":
    main()
