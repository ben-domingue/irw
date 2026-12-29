#!/usr/bin/env python3
# Source: https://doi.org/10.58116/UEK/4VB1UN
# DOI: 10.58116/UEK/4VB1UN
# Wojnarowska, M., & Varese, E. (2026). Survey data on sustainable consumption behaviour among Generation Z consumers [Data set]. Krakow University of Economics Repository (RODBUK). https://doi.org/10.58116/UEK/4VB1UN
# Data: Survey_Generation_Z.xlsx
# License: CC BY 4.0 (CC BY 4.0 on the Krakow University of Economics Repository (RODBUK) record)
# Codebook: 00_readme.txt
# Generation Z consumers in Italy, 506 people. How often eight food categories are eaten (never to always, 1-5), how often they are bought (1-5), and seven statements on what drives food purchases and on sustainability (strongly disagree to strongly agree, 1-5).
# Items are named after the file's own column order: eat1-eat8, buy1-buy8, driver1-driver4 and sustain1-sustain3. Answers in words are numbered in their stated order.
# Item text: shipped (column headings and the answers in words).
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
CACHE = os.path.join(ROOT, "automated_finding", "runs", "raw_cache", "wojnarowska_2026_consumption")
FILES = {
    "Survey_Generation_Z.xlsx": ("https://uek.rodbuk.pl/api/access/datafile/310?format=original",
        "1a8d73d29e42250ae66fd8775ec760d2fc40150e13eb638c5c89ffb1515da744"),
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


def write(table, wide, items, allowed, covs, undo=(), top=None, floor=100):
    """Melt `items` ({source column: item code}) and write one IRW table.

    `undo` lists item codes the deposit had reverse-coded; they are returned to the answer given (top - x).
    """
    items = items if isinstance(items, dict) else {c: c for c in items}
    x = wide[list(items) + covs].rename(columns=items).copy()
    x.insert(0, "id", wide["id"])
    long = x.melt(id_vars=["id"] + covs, value_vars=list(dict.fromkeys(items.values())), var_name="item", value_name="resp")
    long["resp"] = pd.to_numeric(long["resp"], errors="coerce")
    long = long.dropna(subset=["resp"])
    bad = ~long["resp"].isin(allowed)
    if bad.any():
        print(table, "dropped", int(bad.sum()), "cells outside the scale:", sorted(long.loc[bad, "resp"].unique())[:8])
    long = long[~bad]
    long["resp"] = long["resp"].astype(int)
    if undo:
        assert set(undo) <= set(long["item"])
        long["resp"] = long["resp"].where(~long["item"].isin(undo), top - long["resp"])
    key = ["id", "item"] + (["wave"] if "wave" in covs else [])
    long = long[["id", "item", "resp"] + covs].sort_values(key)
    assert not long.duplicated(key).any()
    assert long["id"].nunique() >= floor and long["item"].nunique() == len(set(items.values()))
    fails = [c for c in run_qc(long, permitted_values=allowed) if c.status == "fail"]
    assert not fails, fails
    os.makedirs(OUT, exist_ok=True)
    long.to_csv(os.path.join(OUT, table + ".csv"), index=False)
    print(f"{table}: {long['id'].nunique()} ids, {long['item'].nunique()} items, {len(long)} rows")


def main():
    d = pd.read_excel(raw("Survey_Generation_Z.xlsx"))
    assert len(d) == 506
    d["id"] = range(1, 507)
    d["cov_gender"] = d["Gender identity"]
    col = list(d.columns)
    freq = {"never": 1, "rarely": 2, "sometimes": 3, "often": 4, "always": 5}
    agree = next(sorted(set(d[c].dropna().str.strip().str.lower())) for c in col if c.startswith("How much do you agree"))
    mid = [a for a in agree if a not in ("strongly disagree", "disagree", "agree", "strongly agree")]
    assert len(mid) == 1
    level = {"strongly disagree": 1, "disagree": 2, mid[0]: 3, "agree": 4, "strongly agree": 5}
    groups = (("eat", "How often do you consume each", freq, 8), ("buy", "When you personally go grocery", freq, 8),
              ("driver", "How much do you agree with the following", level, 4), ("sustain", "How much do you agree with these", level, 3))
    names = {}
    for key, start, codes, n in groups:
        cs = [c for c in col if c.startswith(start)]
        assert len(cs) == n
        for i, c in enumerate(cs, 1):
            v = d[c].str.strip().str.lower()
            assert set(v.dropna()) <= set(codes), c
            d[c] = v.map(codes)
            names[c] = f"{key}{i}"
    pick = lambda k: {c: n for c, n in names.items() if n.rstrip("12345678") in k}
    write("wojnarowska_2026_food_eaten", d, pick(("eat",)), [1, 2, 3, 4, 5], ["cov_gender"])
    write("wojnarowska_2026_food_bought", d, pick(("buy",)), [1, 2, 3, 4, 5], ["cov_gender"])
    write("wojnarowska_2026_food_attitudes", d, pick(("driver", "sustain")), [1, 2, 3, 4, 5], ["cov_gender"])


if __name__ == "__main__":
    main()
