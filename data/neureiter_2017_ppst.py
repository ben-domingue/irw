#!/usr/bin/env python3
# Source: https://doi.org/10.1371/journal.pone.0187859
# DOI: 10.1371/journal.pone.0187859
# Neureiter, E., Hajfani, L., Ahnis, A., Mierke, A., Rose, M., Danzer, G., & Klapp, B. F. (2017). An introduction to the ‘Psycho-Physiological-Stress-Test’ (PPST)—A standardized instrument for evaluating stress reactions. PLOS ONE, 12(12), e0187859. https://doi.org/10.1371/journal.pone.0187859
# Data: journal.pone.0187859.s001.sav
# License: CC BY 4.0 (stated in the article)
# Codebook: none
# Patients of a psychosomatic clinic. Seven ratings after each of four sets of tasks, 0 (not at all) to 4 (completely); wave is the set (1 own pace, 2 and 3 set pace, 4 own pace).
# Five later rows repeat a journal number and its data; the first is kept. Physiological measures and expectations are not used.
# Item text: not shipped -- the file has short names only.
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
CACHE = os.path.join(ROOT, "automated_finding", "runs", "raw_cache", "neureiter_2017_ppst")
FILES = {
    'journal.pone.0187859.s001.sav': ('https://journals.plos.org/plosone/article/file?type=supplementary&id=10.1371/journal.pone.0187859.s001',
        'ffbc078b84970cba59565a8c92d0121abba1cbaa8d5ba0b3272a0950e4a864e9'),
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
    d = pd.read_spss(raw('journal.pone.0187859.s001.sav'), convert_categoricals=False)
    assert len(d) == 139
    d = d.drop_duplicates("Jour_Nr").reset_index(drop=True)
    assert len(d) == 134
    d["id"] = range(1, 135)
    d["cov_gender"] = d["Gender"].map({0: "female", 1: "male"})
    d["cov_age"] = d["Age"]
    low = {c.lower().replace("chalenge", "challenge"): c for c in d.columns}
    items = ["body_perc", "challenge_tasks", "annoyance_tasks", "anger_performance", "anger_task", "fear_failure", "pleased_success"]
    parts = []
    for w, phase in enumerate(("challenge1", "complex1", "complex2", "challenge2"), 1):
        x = d[["id", "cov_gender", "cov_age"]].copy()
        for i in items:
            x[i] = d[low[f"{i}_{phase}"]]
        x["wave"] = w
        parts.append(x)
    write("neureiter_2017_ppst", pd.concat(parts, ignore_index=True), items, [0, 1, 2, 3, 4], ["wave", "cov_gender", "cov_age"])


if __name__ == "__main__":
    main()
