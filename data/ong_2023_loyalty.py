#!/usr/bin/env python3
# Source: https://figshare.com/articles/dataset/Determination_of_Loyalty_among_High_School_Students_to_Retain_in_the_Same_University_for_Higher_Education_xlsx/21441711
# DOI: 10.6084/m9.figshare.21441711
# Ong, A. K. S., Prasetyo, Y. T., Dangaran, V. C. C., Gudez, M. A. D., Juanier, J. I. M., Paulite, G. A. D., Yambot, R. X. R., Persada, S. F., Nadlifatin, R., & Ayuwati, I. D. (2023). Determination of loyalty among high school students to retain in the same university for higher education: An integration of Self-Determination Theory and Extended Theory of Planned Behavior. PLOS ONE, 18(11), e0286185. https://doi.org/10.1371/journal.pone.0286185
# Data: Raw_Data.xlsx
# License: CC BY 4.0 (stated on the deposit)
# Codebook: none
# The second row of the sheet has the headings; the key to the codes below the data is not part of it. The columns II1-II3 and A1-A5 are not built, because their names are not explained.
# 22 later rows that repeat the whole of an earlier row are dropped.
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
CACHE = os.path.join(ROOT, "automated_finding", "runs", "raw_cache", "ong_2023_loyalty")
FILES = {
    'Raw_Data.xlsx': ('https://ndownloader.figshare.com/files/38059347',
        'cf80a3d59744e16777ed325a2389dd4d347bc47bf8a33ed6d0f8d1681a37e0c4'),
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
    d = pd.read_excel(raw('Raw_Data.xlsx'))
    d.columns = d.iloc[0].astype(str)
    d = d.loc[:, d.columns != "nan"]
    d = d[pd.to_numeric(d["SL1"], errors="coerce").notna()].reset_index(drop=True)
    assert len(d) == 1224
    items = sorted(set([f"SL{i}" for i in range(1, 5)]) | set([f"TF{i}" for i in range(1, 5)]) | set([f"AP{i}" for i in range(1, 5)]) | set([f"PO{i}" for i in range(1, 7)]) | set([f"SF{i}" for i in range(1, 9)]) | set([f"FP{i}" for i in range(1, 6)]) | set([f"KP{i}" for i in range(1, 5)]) | set([f"IR{i}" for i in range(1, 6)]) | set([f"AU{i}" for i in range(1, 6)]) | set([f"RE{i}" for i in range(1, 8)]) | set([f"CO{i}" for i in range(1, 6)]) | set([f"EM{i}" for i in range(1, 6)]) | set([f"PBC{i}" for i in range(1, 6)]) | set([f"SS{i}" for i in range(1, 6)]))
    d = d[~(d.duplicated() & (d[items].nunique(axis=1) >= 3))].reset_index(drop=True)
    assert len(d) == 1202
    d["id"] = range(1, 1203)
    d["cov_gender"] = pd.to_numeric(d["Gender"], errors="coerce").map({1: "male", 2: "female"})
    d["cov_age_band"] = pd.to_numeric(d["Age"], errors="coerce")
    covs = ['cov_gender', 'cov_age_band']
    write("ong_2023_loyalty_loyalty", d, [f"SL{i}" for i in range(1, 5)], list(range(1, 6)), covs)
    write("ong_2023_loyalty_fee", d, [f"TF{i}" for i in range(1, 5)], list(range(1, 6)), covs)
    write("ong_2023_loyalty_admission", d, [f"AP{i}" for i in range(1, 5)], list(range(1, 6)), covs)
    write("ong_2023_loyalty_programs", d, [f"PO{i}" for i in range(1, 7)], list(range(1, 6)), covs)
    write("ong_2023_loyalty_facility", d, [f"SF{i}" for i in range(1, 9)], list(range(1, 6)), covs)
    write("ong_2023_loyalty_faculty", d, [f"FP{i}" for i in range(1, 6)], list(range(1, 6)), covs)
    write("ong_2023_loyalty_kinship", d, [f"KP{i}" for i in range(1, 5)], list(range(1, 6)), covs)
    write("ong_2023_loyalty_ranking", d, [f"IR{i}" for i in range(1, 6)], list(range(1, 6)), covs)
    write("ong_2023_loyalty_autonomy", d, [f"AU{i}" for i in range(1, 6)], list(range(1, 6)), covs)
    write("ong_2023_loyalty_relatedness", d, [f"RE{i}" for i in range(1, 8)], list(range(1, 6)), covs)
    write("ong_2023_loyalty_competency", d, [f"CO{i}" for i in range(1, 6)], list(range(1, 6)), covs)
    write("ong_2023_loyalty_empathy", d, [f"EM{i}" for i in range(1, 6)], list(range(1, 6)), covs)
    write("ong_2023_loyalty_control", d, [f"PBC{i}" for i in range(1, 6)], list(range(1, 6)), covs)
    write("ong_2023_loyalty_satisfaction", d, [f"SS{i}" for i in range(1, 6)], list(range(1, 6)), covs)


if __name__ == "__main__":
    main()
