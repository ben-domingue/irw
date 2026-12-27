#!/usr/bin/env python3
# Source: https://figshare.com/articles/dataset/Dataset_Psychological_distress_and_Coping_strategies_NEM_xlsx/19478744
# DOI: 10.6084/m9.figshare.19478744
# Mozid, N. E. (2022). Association between psychological distress and coping strategies among students engaged in online learning. PLOS ONE, 17(7), e0270877. https://doi.org/10.1371/journal.pone.0270877
# Data: Dataset_Psychological_distress_and_Coping_strategies_NEM.xlsx
# License: CC BY 4.0 (stated on the deposit)
# Codebook: none
# The file has one column for each of the 14 coping strategies. Psychological distress is in the file as a category only.
# 2 later rows that repeat the whole of an earlier row are dropped.
# Item text: not shipped -- a published questionnaire (Brief COPE); the columns are numbered only.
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
CACHE = os.path.join(ROOT, "automated_finding", "runs", "raw_cache", "mozid_2022_cope")
FILES = {
    'Dataset_Psychological_distress_and_Coping_strategies_NEM.xlsx': ('https://ndownloader.figshare.com/files/34614995',
        '9acd599d493403ace8add034166f5de4ec53afc221afdd23bb35841789b25671'),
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
    d = pd.read_excel(raw('Dataset_Psychological_distress_and_Coping_strategies_NEM.xlsx'))
    assert len(d) == 210
    items = sorted(set([f"Cope {i}" for i in range(1, 15)]))
    d = d[~(d.duplicated() & (d[items].nunique(axis=1) >= 3))].reset_index(drop=True)
    assert len(d) == 208
    d["id"] = range(1, 209)
    d["cov_gender_code"] = d["Gender"]
    d["cov_age_band"] = d["Age"]
    covs = ['cov_gender_code', 'cov_age_band']
    write("mozid_2022_cope", d, [f"Cope {i}" for i in range(1, 15)], list(range(1, 5)), covs)


if __name__ == "__main__":
    main()
