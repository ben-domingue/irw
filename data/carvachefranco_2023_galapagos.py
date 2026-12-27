#!/usr/bin/env python3
# Source: https://doi.org/10.1371/journal.pone.0293480
# DOI: 10.1371/journal.pone.0293480
# Carvache-Franco, M., Carvache-Franco, W., Hernández-Lara, A. B., & Carvache-Franco, O. (2023). Effects of motivations in marine protected areas: The case of Galápagos Islands. PLOS ONE, 18(11), e0293480. https://doi.org/10.1371/journal.pone.0293480
# Data: journal.pone.0293480.s001.sav
# License: CC BY 4.0 (stated in the article)
# Codebook: none
# 407 tourists in the Galápagos Islands. Twelve reasons for the visit, and four questions on satisfaction, return and recommendation, all 1 to 5. One answer of 56 is dropped.
# A second article on the same tourists (10.1371/journal.pone.0316614, built as carvachefranco_2025_recreation) has the same four satisfaction answers; they are in this table only.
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
CACHE = os.path.join(ROOT, "automated_finding", "runs", "raw_cache", "carvachefranco_2023_galapagos")
FILES = {
    'journal.pone.0293480.s001.sav': ('https://journals.plos.org/plosone/article/file?type=supplementary&id=10.1371/journal.pone.0293480.s001',
        '1dcf729eb1feb5958aafed3e171b584bde3b8137aecf17b68401a7dd5568f4ab'),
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
    d = pd.read_spss(raw('journal.pone.0293480.s001.sav'), convert_categoricals=False)
    d = d.dropna(subset=["Origin"]).reset_index(drop=True)
    assert len(d) == 407
    d["id"] = range(1, 408)
    d["cov_gender"] = d["Gender"].map({1: "male", 2: "female"})
    d["cov_origin"] = d["Origin"].map({1: "domestic", 2: "foreign"})
    covs = ["cov_gender", "cov_origin"]
    mot = list(d.loc[:, "To_share_with_locals":"Activities_at_the_beach"].columns)
    sat = list(d.loc[:, "Overall_satisfaction":"I_will_say_positive_things_when_I_talk_about_Salinas"].columns)
    assert len(mot) == 12 and len(sat) == 4
    write("carvachefranco_2023_galapagos_motives", d, mot, [1, 2, 3, 4, 5], covs)
    write("carvachefranco_2023_galapagos_loyalty", d, sat, [1, 2, 3, 4, 5], covs)


if __name__ == "__main__":
    main()
