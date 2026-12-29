#!/usr/bin/env python3
# Source: https://doi.org/10.1371/journal.pone.0229246
# DOI: 10.1371/journal.pone.0229246
# Metregiste, D., Boucaud-Maitre, D., Aubert, L., Noubou, L., & Jehel, L. (2020). Explanatory factors of post-traumatic distress and burnout among hospital staff 6 months after Hurricane Irma in Saint-Martin and Saint-Barthelemy. PLOS ONE, 15(3), e0229246. https://doi.org/10.1371/journal.pone.0229246
# Data: journal.pone.0229246.s001.xls
# License: CC BY 4.0 (stated in the article)
# Codebook: none
# 262 staff. The item code is the question number in the questionnaire (32 to 38). Question 38 (enough energy for family and friends) is stored reversed, as its heading and its positive correlation with the others show; it is returned to the answer given.
# Item text: not shipped -- the column headings hold the wording; no grant found for the CBI text used here.
# PII: none in the file.
# id is the row position in the source file unless stated above; resp is as recorded unless stated above.

import hashlib
import os
import sys
import urllib.request

import pandas as pd
import re

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from irw_validate._checks import run_qc  # noqa: E402

OUT = os.path.join(ROOT, "automated_finding", "irw_output")
CACHE = os.path.join(ROOT, "automated_finding", "runs", "raw_cache", "metregiste_2020_burnout")
FILES = {
    'journal.pone.0229246.s001.xls': ('https://journals.plos.org/plosone/article/file?type=supplementary&id=10.1371/journal.pone.0229246.s001',
        '7e433a62799bf83864106052218927d7fba2a9c20b808e08e4060ced63c1cc52'),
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
    d = pd.read_excel(raw('journal.pone.0229246.s001.xls'))
    d.columns = [str(c).strip() for c in d.columns]
    d.columns = [f"q{re.search(r'(\d+)', c)[1]}" if re.match(r"\[\d+ ?-", c) else c for c in d.columns]
    assert len(d) == 262
    d["id"] = range(1, 263)
    scales = {
        'burnout': ['q32', 'q33', 'q34', 'q35', 'q36', 'q37', 'q38'],
    }
    every = [c for v in scales.values() for c in v]
    covs = []
    undo = {'burnout': ['q38']}  # stored as 4 minus the answer
    for name, items in scales.items():
        write("metregiste_2020_" + name, d, items, list(range(0, 5)), covs, undo=undo.get(name, ()), top=4)


if __name__ == "__main__":
    main()
