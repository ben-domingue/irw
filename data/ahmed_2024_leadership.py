#!/usr/bin/env python3
# Source: https://doi.org/10.1371/journal.pone.0306912
# DOI: 10.1371/journal.pone.0306912
# Ahmed, M., & Ishfaq Khan, M. (2024). Unpacking the paradoxical impact of ethical leadership on employees’ pro-social rule-breaking behavior: The interplay of employees’ psychological capital and moral identity. PLOS ONE, 19(8), e0306912. https://doi.org/10.1371/journal.pone.0306912
# Data: journal.pone.0306912.s001.sav
# License: CC BY 4.0 (stated in the article)
# Codebook: none
# 515 employees. Value labels: 1 strongly disagree to 5 strongly agree.
# Item text: not shipped -- no wording in the variable labels; the scales are published instruments.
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
CACHE = os.path.join(ROOT, "automated_finding", "runs", "raw_cache", "ahmed_2024_leadership")
FILES = {
    'journal.pone.0306912.s001.sav': ('https://journals.plos.org/plosone/article/file?type=supplementary&id=10.1371/journal.pone.0306912.s001',
        '055086a5d030d3fd8a2cb383884447a5dc8bed64f87185dc9fff6d1032a1d492'),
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
    d = pd.read_spss(raw('journal.pone.0306912.s001.sav'), convert_categoricals=False)
    assert len(d) == 515
    d["id"] = range(1, 516)
    d["cov_gender"] = d["Gender"].map({1: "male", 2: "female"})
    d["cov_marital"] = d["Marital"].map({1: "single", 2: "married"})
    d["cov_education"] = d["Education"].map({1: "bachelor", 2: "masters", 3: "MS/MPhil", 4: "PhD"})
    scales = {
        'ethical': [f"ELS{i}" for i in range(1, 11)],
        'moral_identity': [f"MID{i}" for i in range(1, 6)],
        'psycap': [f"PC{i}" for i in range(1, 13)],
        'rulebreaking': [f"PSRB{i}" for i in range(1, 14)],
    }
    every = [c for v in scales.values() for c in v]
    d["cov_repeated_row"] = repeated(d, every)
    covs = ['cov_gender', 'cov_marital', 'cov_education', 'cov_repeated_row']
    for name, items in scales.items():
        write("ahmed_2024_leadership_" + name, d, items, list(range(1, 6)), covs)


if __name__ == "__main__":
    main()
