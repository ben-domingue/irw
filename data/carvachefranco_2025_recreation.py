#!/usr/bin/env python3
# Source: https://doi.org/10.1371/journal.pone.0316614
# DOI: 10.1371/journal.pone.0316614
# Carvache-Franco, M., Bagarić, L., Carvache-Franco, O., & Carvache-Franco, W. (2025). Segmentation by recreation experiences of demand in coastal and marine destinations: A study in Galapagos, Ecuador. PLOS ONE, 20(1), e0316614. https://doi.org/10.1371/journal.pone.0316614
# Data: journal.pone.0316614.s001.xlsx
# License: CC BY 4.0 (stated in the article)
# Codebook: none
# 407 tourists in the Galápagos Islands. Seventeen statements on the experience, 1 (least important) to 5 (very important).
# The same tourists are in 10.1371/journal.pone.0293480 (built as carvachefranco_2023_galapagos); the four satisfaction questions are in both files and are built there. The order of the rows was not used to link the two.
# Item text: not shipped -- the scales are published ones or adapted from them, with no grant found; the file holds item codes only.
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
CACHE = os.path.join(ROOT, "automated_finding", "runs", "raw_cache", "carvachefranco_2025_recreation")
FILES = {
    'journal.pone.0316614.s001.xlsx': ('https://journals.plos.org/plosone/article/file?type=supplementary&id=10.1371/journal.pone.0316614.s001',
        'da89555db9799fe918320fdc637a088d843c5ae6b359cd449c623b7221ede661'),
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
    d = pd.read_excel(raw('journal.pone.0316614.s001.xlsx'))
    d = d.iloc[1:].dropna(subset=["GENDER"]).reset_index(drop=True)
    assert len(d) == 407, len(d)
    d["id"] = range(1, 408)
    d["cov_gender"] = pd.to_numeric(d["GENDER"]).map({1: "male", 2: "female"})
    a = [i for i, c in enumerate(d.columns) if str(c).startswith("LOTS_OF_ACTIVITY")][0]
    items = [str(c).strip() for c in d.columns[a:a + 17]]
    d = d.rename(columns={c: str(c).strip() for c in d.columns})
    assert items[-1].startswith("STIMULATE_CURIOSITY")
    write("carvachefranco_2025_recreation", d, items, [1, 2, 3, 4, 5], ["cov_gender"])


if __name__ == "__main__":
    main()
