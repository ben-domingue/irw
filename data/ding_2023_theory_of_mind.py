#!/usr/bin/env python3
# Source: https://doi.org/10.6084/m9.figshare.22044404.v1
# DOI: 10.6084/m9.figshare.22044404.v1
# Ding, N., Miller, R., & Clayton, N. S. (2023). Inhibition and cognitive flexibility are related to prediction of one's own future preferences in young British and Chinese children. Cognition, 236, 105433. https://doi.org/10.1016/j.cognition.2023.105433
# Data: ef_tom.csv
# License: CC BY 4.0 (from the DataCite record)
# Codebook: none
# Children aged 3 to 5 in Britain and China, 182 children. Five theory of mind tasks (diverse desire, diverse belief, knowledge access, contents false belief, location false belief), 0 fail and 1 pass.
# Left out: the executive function tasks (scores only) and the future preference task (trials are numbered after some were dropped, so a trial number does not name one item).
# The file codes country and gender as 1 and 2 without a key, so they ship as coded.
# Item text: not shipped -- the deposit has only task names.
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
CACHE = os.path.join(ROOT, "automated_finding", "runs", "raw_cache", "ding_2023_theory_of_mind")
FILES = {
    'ef_tom.csv': ('https://ndownloader.figshare.com/files/39224969',
        '37ecf6bd30f13a9245e31bf44587c3874fd8b1ba2733266f12fcca582958714a'),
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
    d = pd.read_csv(raw("ef_tom.csv"), skiprows=1, encoding="utf-8-sig")
    assert len(d) == 182 and d["ID"].is_unique
    d["id"] = range(1, 183)
    d["cov_age"], d["cov_gender"], d["cov_country"] = d["Age"], d["Gender"], d["Country"]
    write("ding_2023_theory_of_mind", d, ["DiverseDesire", "DiverseBelief", "KnowledgeAccess", "FalseBeliefContent", "FalseBeliefLocation"], [0, 1],
          ["cov_age", "cov_gender", "cov_country"])


if __name__ == "__main__":
    main()
