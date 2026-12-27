#!/usr/bin/env python3
# Source: https://doi.org/10.6084/m9.figshare.33268389
# DOI: 10.6084/m9.figshare.33268389
# Hu, D. (2026). De-identified Survey Data and Analysis Materials for “Agent-Assisted Smart Tourism Itinerary Planning: Modular Architecture, Prototype Implementation, and User Evaluation” [Data set]. figshare. https://doi.org/10.6084/m9.figshare.33268389
# Data: responses_deidentified_raw.csv
# License: CC BY 4.0 (stated in the deposit's DataCite record)
# Codebook: https://ndownloader.figshare.com/files/67604427
# 108 people planned with the agent prototype (treat 1) and 102 by hand (treat 0). The raw answers are used; the codebook lists the items the author later reversed (Q01, Q04, Q09, Q16, Q18, Q19, Q20, Q22).
# Item text: shipped (codebook.csv, Chinese and English).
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
CACHE = os.path.join(ROOT, "automated_finding", "runs", "raw_cache", "hu_2026_agentplanning")
FILES = {
    'responses_deidentified_raw.csv': ('https://ndownloader.figshare.com/files/67604448',
        'bd8f285f328cb9164da6e2e0908dea062d2726c7bf848f4c5097d1d5827f68aa'),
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
    d = pd.read_csv(raw('responses_deidentified_raw.csv'))
    assert len(d) == 210
    d["id"] = range(1, 211)
    d["treat"] = (d["condition"] == "Agent").astype(int)
    scales = {
        'information': ['Q01', 'Q02', 'Q03', 'Q04', 'Q05'],
        'completeness': ['Q06', 'Q07', 'Q08', 'Q09', 'Q10'],
        'personalization': ['Q11', 'Q12', 'Q13', 'Q14'],
        'executability': ['Q15', 'Q16', 'Q17', 'Q18'],
        'load': ['Q19', 'Q20', 'Q21', 'Q22', 'Q23'],
        'satisfaction': ['Q24', 'Q25', 'Q26', 'Q27'],
    }
    every = [c for v in scales.values() for c in v]
    d["cov_repeated_row"] = repeated(d, every)
    covs = ['treat', 'cov_repeated_row']
    for name, items in scales.items():
        write("hu_2026_agentplanning_" + name, d, items, list(range(1, 6)), covs)


if __name__ == "__main__":
    main()
