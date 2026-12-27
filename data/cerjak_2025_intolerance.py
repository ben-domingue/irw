#!/usr/bin/env python3
# Source: https://doi.org/10.1371/journal.pone.0325607
# DOI: 10.1371/journal.pone.0325607
# Cerjak, M., Antoniak, M. A., Šálková, D., Pepliński, B., Białowąs, S., & Mesić, Ž. (2025). Modeling predictors of behavior of American consumers suffering from food intolerances or food allergies. PLOS ONE, 20(6), e0325607. https://doi.org/10.1371/journal.pone.0325607
# Data: journal.pone.0325607.s001.csv
# License: CC BY 4.0 (stated in the article)
# Codebook: none
# 1,088 adults. The block SK is not named in the article and is not built. The free-text answers on symptoms are not used.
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
CACHE = os.path.join(ROOT, "automated_finding", "runs", "raw_cache", "cerjak_2025_intolerance")
FILES = {
    'journal.pone.0325607.s001.csv': ('https://journals.plos.org/plosone/article/file?type=supplementary&id=10.1371/journal.pone.0325607.s001',
        '7c47a6232b7e69e88b720f2cf8b779746a636661c6954952b6d0e0f3377637c0'),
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
    d = pd.read_csv(raw('journal.pone.0325607.s001.csv'))
    assert len(d) == 1088
    d["id"] = range(1, 1089)
    scales = {
        'attitude': [f"A{i}" for i in range(1, 7)],
        'norms': ['SN7', 'SN8', 'SN9', 'SN10'],
        'self_efficacy': ['PBCSE11', 'PBCSE12', 'PBCSE13', 'PBCSE14', 'PBCSE15'],
        'intention': ['I16', 'I17', 'I18', 'I19'],
        'buying': ['BB20', 'BB21', 'BB22', 'BB23'],
        'susceptibility': ['PSu24', 'PSu25', 'PSu26', 'PSu27'],
        'severity': ['PSe28', 'PSe29', 'PSe30', 'PSe31'],
        'motivation': ['HM32', 'HM33', 'HM34', 'HM35'],
        'benefits': ['PBRE36', 'PBRE37', 'PBRE38', 'PBRE39', 'PBRE40'],
        'barriers': ['PB41', 'PB42', 'PB43', 'PB44', 'PB45'],
        'cues': ['CtA46', 'CtA47', 'CtA48', 'CtA49'],
        'vulnerability': ['PV50', 'PV51', 'PV52', 'PV53'],
        'cost': ['RC54', 'RC55', 'RC56', 'RC57', 'RC58'],
    }
    every = [c for v in scales.values() for c in v]
    covs = []
    for name, items in scales.items():
        write("cerjak_2025_intolerance_" + name, d, items, list(range(1, 8)), covs)


if __name__ == "__main__":
    main()
