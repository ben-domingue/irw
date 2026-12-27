#!/usr/bin/env python3
# Source: https://doi.org/10.1371/journal.pone.0229296
# DOI: 10.1371/journal.pone.0229296
# Wietlisbach, M., Benden, C., Koutsokera, A., Jahn, K., Soccal, P. M., & Radtke, T. (2020). Perceptions towards physical activity in adult lung transplant recipients with cystic fibrosis. PLOS ONE, 15(2), e0229296. https://doi.org/10.1371/journal.pone.0229296
# Data: journal.pone.0229296.s005.xlsx
# License: CC BY 4.0 (stated in the article)
# Codebook: none
# 111 people with cystic fibrosis who had a lung transplant. Motives and barriers are rated 0 (not at all relevant) to 6 (highly relevant); EQ-5D-5L is 1 to 5, higher is worse.
# Item text: not shipped -- the file has short names for the motives and barriers; EQ-5D is a published questionnaire with no grant found.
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
CACHE = os.path.join(ROOT, "automated_finding", "runs", "raw_cache", "wietlisbach_2020_pa")
FILES = {
    'journal.pone.0229296.s005.xlsx': ('https://journals.plos.org/plosone/article/file?type=supplementary&id=10.1371/journal.pone.0229296.s005',
        '4e69446c75c4cdf5cff1244f4f4a64ecea041032d104320ff6fd0858443052e7'),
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
    d = pd.read_excel(raw('journal.pone.0229296.s005.xlsx'))
    assert len(d) == 111
    d["id"] = range(1, 112)
    mot = [c for c in d.columns if c.startswith("Mot_")]
    bar = [c for c in d.columns if c.startswith("Bar_")]
    eq = ["EQ5D_MOBILITY", "EQ5D_SELFCARE", "EQ5D_ACTIVITY", "EQ5D_PAIN", "EQ5D_ANXIETY"]
    assert len(mot) == 13 and len(bar) == 19
    write("wietlisbach_2020_pa_motives", d, mot, list(range(7)), [])
    write("wietlisbach_2020_pa_barriers", d, bar, list(range(7)), [])
    write("wietlisbach_2020_pa_eq5d", d, eq, [1, 2, 3, 4, 5], [])


if __name__ == "__main__":
    main()
