#!/usr/bin/env python3
# Source: https://figshare.com/articles/dataset/LRI_data_Baseline_Repository_xlsx/28302872
# DOI: 10.6084/m9.figshare.28302872
# Eze, C. C., Ekeke, N., van Brakel, W., Ossai, E. N., Henry, P., Onyima-Esmai, A., Nwafor, C. C., Murphy-Okpala, N., Meka, A., Ezeakile, O., Njoku, M., Iyama, F. S., Anyaike, C., Egbule, D., & Chukwu, J. (2025). Evaluating effectiveness of self-help groups in reduction of stigma in patients with neglected tropical diseases in Southern Nigeria: A cluster randomised study. PLOS ONE, 20(10), e0327741. https://doi.org/10.1371/journal.pone.0327741
# Data: LRI_data_Baseline_Repository.xlsx
# License: CC BY 4.0 (stated on the deposit)
# Codebook: none
# The round before the programme. cov_group gives the areas that later had self-help groups and those that did not. Each of 21 questions is 0 (no), 1 (once or rarely), 2 (sometimes), 3 (always or often). One stray answer of 4 is dropped. State is not used.
# The round after the programme is not built: 101 of its 543 people have the same answers to all 21 questions.
# 4 later rows that repeat the whole of an earlier row are dropped.
# Item text: not shipped -- a published scale (SARI Stigma Scale) with no grant found; the headings are short names only.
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
CACHE = os.path.join(ROOT, "automated_finding", "runs", "raw_cache", "eze_2025_sari")
FILES = {
    'LRI_data_Baseline_Repository.xlsx': ('https://ndownloader.figshare.com/files/58783000',
        'e12af67fdf8c9d96a77623d46a663058fee5a16f5eacf5f576b20494b5cbc84a'),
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
    d = pd.read_excel(raw('LRI_data_Baseline_Repository.xlsx'), sheet_name="DATA VIEW")
    steps = {"0": 0, "Once/rarely": 1, "Sometimes": 2, "Always/Often": 3}
    for i in range(1, 22):
        v = d[f"SS{i}bYes"].dropna().astype(str).str.strip()
        assert v.isin(list(steps) + ["4"]).all(), v.unique()
        d[f"SS{i}"] = v.map(steps)
    assert len(d) == 635
    items = sorted(set([f"SS{i}" for i in range(1, 22)]))
    d = d[~(d.duplicated() & (d[items].nunique(axis=1) >= 3))].reset_index(drop=True)
    assert len(d) == 631
    d["id"] = range(1, 632)
    d["cov_group"] = d["INTCONTR"].map({"Intervent": "self-help groups", "Control": "control"})
    d["cov_age_band"] = d["V1Age_category"]
    d["cov_gender"] = d["V2Gender"].str.lower()
    d["cov_disease"] = d["V12Diagnosis"]
    covs = ['cov_group', 'cov_age_band', 'cov_gender', 'cov_disease']
    write("eze_2025_sari", d, [f"SS{i}" for i in range(1, 22)], list(range(0, 4)), covs)


if __name__ == "__main__":
    main()
